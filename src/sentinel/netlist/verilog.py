"""Convert a conservative subset of scalar structural Verilog into a Circuit."""

import re

from pydantic import ValidationError

from sentinel.schemas import Circuit, Gate, GateType

from .graph import NetlistError, NetlistGraph

_IDENT = r"[A-Za-z_$][A-Za-z0-9_$]*(?:\[\d+\])?"
_DECL = re.compile(
    rf"\b(input|output|inout)\b\s*(?:(?:wire|reg|logic|signed)\s+)*(\[\s*\d+\s*:\s*\d+\s*\]\s*)?([^;]+);",
    re.IGNORECASE,
)
_VECTOR = re.compile(r"\[\s*(\d+)\s*:\s*(\d+)\s*\]\s*(" + _IDENT + r")$")
_TOKEN = re.compile(r"\s*(~\^|\^~|&&|\|\||[()!~&|^]|" + _IDENT + r")")
_CELL = re.compile(r"^([A-Za-z_$][A-Za-z0-9_$]*)\s*(?:#\s*\(.*\)\s*)?([A-Za-z_$][A-Za-z0-9_$]*)\s*\((.*)\)$", re.DOTALL)
_CONNECTION = re.compile(r"\.\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*\(\s*(" + _IDENT + r")\s*\)")


class _Expression:
    def __init__(self, text: str, add_gate):
        self.tokens = []
        position = 0
        while position < len(text):
            match = _TOKEN.match(text, position)
            if not match:
                raise NetlistError(f"unsupported structural Verilog expression near {text[position:position + 24]!r}")
            self.tokens.append(match.group(1))
            position = match.end()
        self.index = 0
        self.add_gate = add_gate

    def parse(self) -> str:
        result = self._expr(0)
        if self.index != len(self.tokens):
            raise NetlistError(f"unexpected Verilog expression token {self.tokens[self.index]!r}")
        return result

    def _expr(self, minimum: int) -> str:
        if self.index >= len(self.tokens):
            raise NetlistError("incomplete structural Verilog expression")
        token = self.tokens[self.index]
        self.index += 1
        if token in ("~", "!"):
            value = self._expr(4)
            left = self.add_gate(GateType.NOT, (value,))
        elif token == "(":
            left = self._expr(0)
            if self.index >= len(self.tokens) or self.tokens[self.index] != ")":
                raise NetlistError("unmatched parenthesis in structural Verilog expression")
            self.index += 1
        elif re.fullmatch(_IDENT, token):
            left = token
        else:
            raise NetlistError(f"unexpected structural Verilog token {token!r}")

        precedence = {"|": 1, "||": 1, "^": 2, "~^": 2, "^~": 2, "&": 3, "&&": 3}
        while self.index < len(self.tokens):
            operator = self.tokens[self.index]
            level = precedence.get(operator, -1)
            if level < minimum:
                break
            self.index += 1
            right = self._expr(level + 1)
            kind = {"|": GateType.OR, "||": GateType.OR, "^": GateType.XOR, "~^": GateType.XNOR,
                    "^~": GateType.XNOR, "&": GateType.AND, "&&": GateType.AND}[operator]
            left = self.add_gate(kind, (left, right))
        return left


def _expand(name: str, vector: str | None) -> list[str]:
    if vector:
        match = _VECTOR.fullmatch(vector.strip() + name)
        if not match:
            raise NetlistError(f"unsupported Verilog vector declaration for {name!r}")
        high, low, base = match.groups()
        step = 1 if int(high) >= int(low) else -1
        return [f"{base}[{index}]" for index in range(int(high), int(low) + step, step)]
    return [name]


def parse_structural_verilog(text: str, *, name: str = "circuit") -> Circuit:
    """Parse scalar gate primitives and common named-pin standard logic cells.

    Unsupported hierarchy, sequential cells, constants, and technology functions are
    rejected rather than approximated. Gate output net names are preserved for label IDs.
    """
    clean = re.sub(r"/\*.*?\*/", " ", text, flags=re.DOTALL)
    clean = re.sub(r"//[^\n]*", " ", clean)
    clean = re.sub(r"(?m)^\s*`[^\n]*", " ", clean)
    modules = list(re.finditer(
        r"\bmodule\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*(?:#\s*\(.*?\)\s*)?\((.*?)\)\s*;(.*?)\bendmodule\b",
        clean, re.DOTALL,
    ))
    if len(modules) != 1:
        raise NetlistError(f"{name}: expected one flat structural Verilog module; found {len(modules)}")
    module_name, header, body = modules[0].groups()
    primary_inputs: list[str] = []
    primary_outputs: list[str] = []

    def add_decl(direction: str, vector: str | None, names: str) -> None:
        destination = primary_inputs if direction.lower() == "input" else primary_outputs
        if direction.lower() == "inout":
            raise NetlistError(f"{name}: inout ports are outside the combinational scope")
        for raw_name in names.split(","):
            net = raw_name.strip().split()[-1]
            if not re.fullmatch(_IDENT, net):
                raise NetlistError(f"{name}: unsupported Verilog port declaration {raw_name!r}")
            destination.extend(_expand(net, vector))

    # ANSI-style declarations appear in the module header.
    ansi_direction = None
    ansi_vector = None
    for part in header.split(","):
        direction = re.search(r"\b(input|output|inout)\b", part, re.IGNORECASE)
        vector = re.search(r"\[\s*\d+\s*:\s*\d+\s*\]", part)
        if direction:
            ansi_direction = direction.group(1)
            ansi_vector = None
        if vector:
            ansi_vector = vector.group(0)
        if ansi_direction:
            identifier = re.findall(_IDENT, part)
            if identifier:
                add_decl(ansi_direction, ansi_vector, identifier[-1])
    # Classic declarations follow the header in the module body.
    for declaration in list(_DECL.finditer(body)):
        direction, vector, names = declaration.groups()
        add_decl(direction, vector, names)
    body = _DECL.sub(" ", body)
    body = re.sub(r"\b(?:wire|reg|logic|tri|supply0|supply1)\b\s*(?:\[\s*\d+\s*:\s*\d+\s*\]\s*)?[^;]*;", " ", body)
    body = re.sub(r"\b(?:parameter|localparam)\b[^;]*;", " ", body)
    ports_in = tuple(dict.fromkeys(primary_inputs))
    ports_out = tuple(dict.fromkeys(primary_outputs))
    if not ports_in or not ports_out:
        raise NetlistError(f"{name}: module needs declared input and output ports")

    gates: list[Gate] = []
    reserved = set(ports_in) | set(ports_out)
    used = set(ports_in)
    temporary = 0

    def append(kind: GateType, output: str, inputs: tuple[str, ...]) -> None:
        nonlocal temporary
        if output in used:
            raise NetlistError(f"{name}: duplicate Verilog net driver {output!r}")
        gate = Gate(out=output, type=kind, inputs=inputs)
        gates.append(gate)
        used.add(output)

    def lower(kind: GateType, inputs: tuple[str, ...]) -> str:
        nonlocal temporary
        while True:
            out = f"__sentinel_v2b_{temporary}"
            temporary += 1
            if out not in used and out not in reserved:
                break
        append(kind, out, inputs)
        return out

    def output_alias(output: str, source: str) -> None:
        if output == source:
            return
        if output in used:
            raise NetlistError(f"{name}: duplicate Verilog net driver {output!r}")
        if gates and gates[-1].out == source:
            root = gates[-1]
            gates[-1] = Gate(out=output, type=root.type, inputs=root.inputs)
            used.remove(source)
            used.add(output)
        else:
            append(GateType.BUFF, output, (source,))

    statements = [statement.strip() for statement in body.split(";") if statement.strip()]
    primitive_types = {"AND": GateType.AND, "NAND": GateType.NAND, "OR": GateType.OR, "NOR": GateType.NOR,
                       "XOR": GateType.XOR, "XNOR": GateType.XNOR, "NOT": GateType.NOT, "BUF": GateType.BUFF}
    output_pins = {"Y", "Z", "ZN", "Q", "QN", "OUT"}
    power_pins = {"VDD", "VSS", "VPWR", "VGND", "VCC", "GND"}

    for statement in statements:
        statement = re.sub(r"\s+", " ", statement).strip()
        if statement in ("", "end", "begin", "endgenerate") or statement.startswith("genvar "):
            continue
        assignment = re.fullmatch(r"assign\s+(" + _IDENT + r")\s*=\s*(.+)", statement, re.IGNORECASE)
        if assignment:
            output, expression = assignment.groups()
            source = _Expression(expression, lower).parse()
            output_alias(output, source)
            continue

        primitive = re.fullmatch(r"(and|nand|or|nor|xor|xnor|not|buf)\s*(?:[A-Za-z_$][\w$]*\s*)?\((.*)\)", statement, re.IGNORECASE | re.DOTALL)
        if primitive:
            kind = primitive_types[primitive.group(1).upper()]
            connections = [item.strip() for item in primitive.group(2).split(",")]
            if len(connections) < 2 or not all(re.fullmatch(_IDENT, item) for item in connections):
                raise NetlistError(f"{name}: malformed Verilog primitive {statement!r}")
            append(kind, connections[0], tuple(connections[1:]))
            continue

        cell = _CELL.fullmatch(statement)
        if not cell:
            raise NetlistError(f"{name}: unsupported structural Verilog statement {statement[:80]!r}")
        cell_name, _instance, connection_text = cell.groups()
        base = cell_name.upper()
        match = re.match(r"^(NAND|XNOR|AND|NOR|XOR|OR)(\d+)(?:[A-Z0-9_$]+)?$", base)
        if match:
            kind = primitive_types[match.group(1)]
            expected_inputs = int(match.group(2))
        elif re.fullmatch(r"(?:INV|NOT)(?:[A-Z0-9_$]+)?", base):
            kind, expected_inputs = GateType.NOT, 1
        elif re.fullmatch(r"(?:BUF)(?:[A-Z0-9_$]+)?", base):
            kind, expected_inputs = GateType.BUFF, 1
        else:
            raise NetlistError(f"{name}: unsupported technology cell {cell_name!r}; no library mapping is defined")

        pins: dict[str, str] = {}
        position = 0
        while position < len(connection_text):
            connection = _CONNECTION.match(connection_text, position)
            if not connection:
                raise NetlistError(f"{name}: only scalar named-pin cells are supported at {cell_name}")
            pin, net = connection.groups()
            pins[pin.upper()] = net
            position = connection.end()
            comma = re.match(r"\s*,\s*", connection_text[position:])
            if comma:
                position += comma.end()
            elif position < len(connection_text):
                raise NetlistError(f"{name}: malformed named connections at {cell_name}")
        outputs = [(pin, net) for pin, net in pins.items() if pin in output_pins]
        if len(outputs) != 1:
            raise NetlistError(f"{name}: expected one recognized output pin at {cell_name}")
        output_pin, output_net = outputs[0]
        inputs = tuple(net for pin, net in pins.items() if pin not in output_pins and pin not in power_pins)
        if len(inputs) != expected_inputs:
            raise NetlistError(f"{name}: {cell_name} expected {expected_inputs} inputs, found {len(inputs)}")
        append(kind, output_net, inputs)

    try:
        circuit = Circuit(name=name or module_name, inputs=ports_in, outputs=ports_out, gates=tuple(gates))
    except ValidationError as exc:
        raise NetlistError(f"{name}: invalid structural Verilog circuit") from exc
    NetlistGraph(circuit)
    return circuit
