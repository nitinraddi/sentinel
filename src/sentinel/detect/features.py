"""Extract signal and graph features without reference circuits or annotations."""

from collections import Counter
from dataclasses import dataclass
from math import log10, log2

from sentinel.netlist import NetlistGraph
from sentinel.schemas import DetectorConfig, GateFeatures, GateType, Probability
from sentinel.sim import exact_probabilities, propagated_probabilities, sampled_probabilities
from sentinel.sim.probability import input_support

_MAX_PATHS = (1 << 53) - 1
_PARITY = {GateType.XOR, GateType.XNOR}
_AND_OR = {GateType.AND, GateType.NAND, GateType.OR, GateType.NOR}


@dataclass
class _Routes:
    distance: int | None
    outputs: int
    paths: int
    capped: bool
    path_without_parity: bool
    path_without_and_or: bool


def _output_routes(graph: NetlistGraph) -> dict[str, _Routes]:
    """Summarize routes backwards from each primary output."""
    output_bits = {net: 1 << index for index, net in enumerate(graph.circuit.outputs)}
    routes = {}
    for net in reversed(graph.order):
        outputs = output_bits.get(net, 0)
        distance = 0 if outputs else None
        paths = int(bool(outputs))
        without_parity = without_and_or = bool(outputs)
        capped = False
        for child in graph.fan_out[net]:
            route = routes[child]
            if route.distance is None:
                continue
            child_type = graph.drivers[child].type
            steps = route.distance + 1
            distance = steps if distance is None else min(distance, steps)
            outputs |= route.outputs
            paths += route.paths
            capped |= route.capped or paths > _MAX_PATHS
            without_parity |= route.path_without_parity and child_type not in _PARITY
            without_and_or |= route.path_without_and_or and child_type not in _AND_OR
        routes[net] = _Routes(distance, outputs, min(paths, _MAX_PATHS), capped, without_parity, without_and_or)
    return routes


def _fan_in_cones(graph: NetlistGraph, net_bits: dict[str, int]) -> dict[str, int]:
    """Represent the complete upstream cone of every net as a bit mask."""
    cones = {}
    for net in graph.order:
        cone = 0
        for source in graph.fan_in[net]:
            cone |= cones[source] | net_bits[source]
        cones[net] = cone
    return cones


def _shared_fraction(cone: int, region: int, fan_out_masks: list[int]) -> float:
    """Measure how much upstream logic also feeds nets outside the cone."""
    size = cone.bit_count()
    shared = 0
    while cone:
        bit = cone & -cone
        shared += bool(fan_out_masks[bit.bit_length() - 1] & ~region)
        cone ^= bit
    return shared / size if size else 0.0


def _minority(probability: Probability) -> float:
    assert probability.value is not None  # Exact and propagated methods always return a value.
    return min(probability.value, 1 - probability.value)


def _rarity_gain(graph: NetlistGraph, net: str, minorities: dict[str, float]) -> float:
    """Compare the output to the rarest upstream input with both states modeled."""
    minority = minorities[net]
    upstream = [minorities[source] for source in graph.fan_in[net] if minorities[source] > 0]
    if minority == 0 or not upstream:
        return 0.0
    return max(0.0, log2(min(upstream)) - log2(minority))


def extract_features(graph: NetlistGraph, config: DetectorConfig) -> dict[str, GateFeatures]:
    """Compute the features from the observed circuit and a seeded sample."""
    probabilities = propagated_probabilities(graph)
    probabilities.update(exact_probabilities(graph, max_inputs=config.max_exact_inputs))
    sampled = sampled_probabilities(graph, n_samples=config.sample_count, seed=config.seed)
    minorities = {net: _minority(probability) for net, probability in probabilities.items()}

    indexes = {net: 1 << index for index, net in enumerate(graph.order)}
    fan_out_masks = [sum(indexes[child] for child in graph.fan_out[net]) for net in graph.order]
    cones = _fan_in_cones(graph, indexes)
    support = input_support(graph)
    routes = _output_routes(graph)
    features = {}
    for net, gate in graph.drivers.items():
        route = routes[net]
        neighbors = set(graph.fan_in[net]) | set(graph.fan_out[net])
        types = Counter(graph.drivers[node].type for node in neighbors if node in graph.drivers)
        minority = minorities[net]
        sample_difference = None
        estimate, crosscheck = probabilities[net].value, sampled[net].value
        if estimate is not None and crosscheck is not None:
            sample_difference = abs(estimate - crosscheck)
        features[net] = GateFeatures(
            gate_type=gate.type,
            probability=probabilities[net],
            sampled_probability=sampled[net],
            sample_difference=sample_difference,
            minority_probability=minority,
            minority_log10=log10(minority) if minority else None,
            rarity_gain_bits=_rarity_gain(graph, net, minorities),
            fan_in=len(gate.inputs),
            fan_out=len(graph.fan_out[net]),
            level=graph.levels[net],
            distance_to_output=route.distance,
            cone_primary_inputs=support[net].bit_count(),
            cone_size=cones[net].bit_count(),
            shared_cone_fraction=_shared_fraction(cones[net], cones[net] | indexes[net], fan_out_masks),
            neighbor_gate_counts={kind: types[kind] for kind in GateType if types[kind]},
            reachable_outputs=route.outputs.bit_count(),
            output_paths=route.paths,
            output_paths_capped=route.capped,
            all_paths_via_parity=bool(route.outputs) and not route.path_without_parity,
            all_paths_via_and_or=bool(route.outputs) and not route.path_without_and_or,
        )
    return features
