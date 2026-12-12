"""Represent each net as a node and each gate dependency as a directed edge."""

from collections import deque
from collections.abc import Mapping

from sentinel.schemas import Circuit, Gate, GateType


class NetlistError(ValueError):
    """Report an invalid or unsupported combinational netlist."""


class NetlistGraph:
    """Validate drivers, then index the circuit in dependency order."""

    def __init__(self, circuit: Circuit):
        self.circuit = circuit
        self.drivers: dict[str, Gate] = {}
        self.fan_in: dict[str, tuple[str, ...]] = {net: () for net in circuit.inputs}
        if len(self.fan_in) != len(circuit.inputs):
            raise NetlistError(f"{circuit.name}: duplicate primary input")
        if len(set(circuit.outputs)) != len(circuit.outputs):
            raise NetlistError(f"{circuit.name}: duplicate primary output")
        for gate in circuit.gates:
            if gate.out in self.fan_in:
                raise NetlistError(f"{circuit.name}: duplicate driver for {gate.out}")
            pins = len(gate.inputs)
            if gate.type in (GateType.NOT, GateType.BUFF) and pins != 1:
                raise NetlistError(f"{circuit.name}: {gate.type.value} at {gate.out} needs one input")
            if gate.type not in (GateType.NOT, GateType.BUFF) and pins < 2:
                raise NetlistError(f"{circuit.name}: {gate.type.value} at {gate.out} needs at least two inputs")
            self.drivers[gate.out] = gate
            self.fan_in[gate.out] = tuple(dict.fromkeys(gate.inputs))

        loads: dict[str, list[str]] = {net: [] for net in self.fan_in}
        for net, sources in self.fan_in.items():
            for source in sources:
                if source not in loads:
                    raise NetlistError(f"{circuit.name}: undriven net {source} used by {net}")
                loads[source].append(net)
        for net in circuit.outputs:
            if net not in loads:
                raise NetlistError(f"{circuit.name}: undriven output {net}")
        self.fan_out = {net: tuple(users) for net, users in loads.items()}
        self.order, self.levels = self._topological_order()

    def _topological_order(self) -> tuple[tuple[str, ...], dict[str, int]]:
        pending = {net: len(sources) for net, sources in self.fan_in.items()}
        ready = deque(self.circuit.inputs)
        order = []
        levels = dict.fromkeys(ready, 0)
        while ready:
            net = ready.popleft()
            order.append(net)
            for user in self.fan_out[net]:
                pending[user] -= 1
                if pending[user] == 0:
                    levels[user] = 1 + max(levels[source] for source in self.fan_in[user])
                    ready.append(user)
        if len(order) != len(pending):
            blocked = next(net for net, count in pending.items() if count)
            raise NetlistError(f"{self.circuit.name}: dependency cycle blocks {blocked}")
        return tuple(order), levels

    def ancestors(self, net: str) -> set[str]:
        """Return the fan-in cone, including the named net."""
        return self._walk(net, self.fan_in)

    def descendants(self, net: str) -> set[str]:
        """Return the fan-out cone, including the named net."""
        return self._walk(net, self.fan_out)

    @staticmethod
    def _walk(net: str, edges: Mapping[str, tuple[str, ...]]) -> set[str]:
        seen = {net}
        remaining = [net]
        while remaining:
            current = remaining.pop()
            fresh = set(edges[current]) - seen
            seen.update(fresh)
            remaining.extend(fresh)
        return seen
