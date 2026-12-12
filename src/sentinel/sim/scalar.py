"""Evaluate each gate for a single input vector without using NumPy."""

from collections.abc import Mapping

from sentinel.netlist import NetlistGraph
from sentinel.schemas import GateType


def evaluate_scalar(graph: NetlistGraph, vector: Mapping[str, int]) -> dict[str, int]:
    """Return the value of every net for a complete binary input assignment."""
    if vector.keys() != set(graph.circuit.inputs) or any(bit not in (0, 1) for bit in vector.values()):
        raise ValueError("expected one binary value for every primary input")
    values = {net: int(bit) for net, bit in vector.items()}
    for net in graph.order:
        gate = graph.drivers.get(net)
        if gate is None:
            continue
        bits = [values[source] for source in gate.inputs]
        match gate.type:
            case GateType.AND | GateType.NAND:
                value = all(bits)
            case GateType.OR | GateType.NOR:
                value = any(bits)
            case GateType.XOR | GateType.XNOR:
                value = sum(bits) % 2
            case GateType.NOT | GateType.BUFF:
                value = bits[0]
        if gate.type in (GateType.NAND, GateType.NOR, GateType.XNOR, GateType.NOT):
            value = not value
        values[net] = int(value)
    return values
