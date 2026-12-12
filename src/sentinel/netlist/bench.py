"""Translate BENCH text to the same circuit contract used by Python callers."""

import re
from pathlib import Path

from pydantic import ValidationError

from sentinel.schemas import Circuit, Gate, GateType

from .graph import NetlistError, NetlistGraph

_NET = r"[A-Za-z0-9_.$:\[\]-]+"
_PORT = re.compile(rf"(INPUT|OUTPUT)\s*\(\s*({_NET})\s*\)", re.IGNORECASE)
_GATE = re.compile(rf"({_NET})\s*=\s*([A-Za-z]+)\s*\(\s*(.*?)\s*\)")


def parse_bench(text: str, *, name: str = "circuit") -> Circuit:
    """Parse declarations and assignments, then check the resulting graph."""
    ports: dict[str, list[str]] = {"INPUT": [], "OUTPUT": []}
    gates = []
    for number, original in enumerate(text.splitlines(), start=1):
        line = re.split(r"#|//", original, maxsplit=1)[0].strip()
        if not line:
            continue
        port = _PORT.fullmatch(line)
        if port:
            kind, net = port.groups()
            ports[kind.upper()].append(net)
            continue
        assignment = _GATE.fullmatch(line)
        if not assignment:
            raise NetlistError(f"{name}:{number}: invalid BENCH statement")
        out, kind, arguments = assignment.groups()
        inputs = tuple(argument.strip() for argument in arguments.split(","))
        if any(not re.fullmatch(_NET, source) for source in inputs):
            raise NetlistError(f"{name}:{number}: invalid gate input list")
        kind = kind.upper()
        try:
            gate_type = GateType.BUFF if kind == "BUF" else GateType(kind)
        except ValueError as exc:
            raise NetlistError(f"{name}:{number}: unsupported gate {kind}") from exc
        gates.append(Gate(out=out, type=gate_type, inputs=inputs))

    try:
        circuit = Circuit(name=name, inputs=ports["INPUT"], outputs=ports["OUTPUT"], gates=gates)
    except ValidationError as exc:
        raise NetlistError(f"{name}: declare at least one input and one output") from exc
    NetlistGraph(circuit)
    return circuit


def load_bench(path: Path) -> Circuit:
    """Read a BENCH file, using its stem as the circuit name."""
    return parse_bench(path.read_text(encoding="utf-8-sig"), name=path.stem)


def write_bench(circuit: Circuit) -> str:
    """Serialize the circuit with stable port and gate ordering."""
    lines = [f"INPUT({net})" for net in circuit.inputs]
    lines.extend(["", *(f"OUTPUT({net})" for net in circuit.outputs), ""])
    lines.extend(f"{gate.out} = {gate.type.value}({', '.join(gate.inputs)})" for gate in circuit.gates)
    return "\n".join(lines) + "\n"

