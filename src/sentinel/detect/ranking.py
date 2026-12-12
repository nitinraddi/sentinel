"""Apply transparent ranking rules and collect connected review regions."""

from collections import Counter
from collections.abc import Mapping
from math import log2
from random import Random
from typing import Protocol

from sentinel.netlist import NetlistGraph
from sentinel.schemas import (
    Circuit, DetectionModelInfo, DetectionResult, DetectorConfig, FlaggedGate, GateFeatures,
    RankingMethod, RegionEdge, SuspiciousRegion,
)

from .features import extract_features
from .power import power_model
from .timing import timing_model


class RankingInputs(Protocol):
    """The passive per-gate measurements used by the fixed ranking rules."""

    minority_probability: float
    rarity_gain_bits: float
    distance_to_output: int | None


def _rarity(feature: RankingInputs, config: DetectorConfig) -> float:
    probability = feature.minority_probability
    if not probability:
        return 0.0
    return min((-log2(probability) - 1) / config.rarity_bits_ceiling, 1.0)


def _rule_score(feature: RankingInputs, config: DetectorConfig) -> dict[str, float]:
    rarity = _rarity(feature, config)
    distance = feature.distance_to_output
    proximity = rarity / (1 + distance) if distance is not None else 0.0
    return {
        "rarity": rarity * config.weights.rarity,
        "rarity_gain": min(feature.rarity_gain_bits / config.gain_bits_ceiling, 1.0) * config.weights.rarity_gain,
        "output_proximity": proximity * config.weights.output_proximity,
    }


def _reasons(feature: GateFeatures, contributions: dict[str, float]) -> tuple[str, ...]:
    if "random" in contributions:
        return ("Seeded random order for baseline comparison.",)
    if not feature.minority_probability:
        if feature.probability.method == "exact":
            return ("Exact enumeration found a constant signal under the input model.",)
        return ("Propagation estimated an endpoint probability. A zero estimate gives no rarity points.",)
    distance = feature.distance_to_output
    steps = "step" if distance == 1 else "steps"
    route = "The gate drives a primary output." if distance == 0 else f"The nearest primary output is {distance} gate {steps} away."
    messages = {
        "rarity": f"Minority-state probability {feature.minority_probability:.5g} ({feature.probability.method}).",
        "rarity_gain": "The output minority state is rarer than the minority states of inputs with two nonzero estimates.",
        "output_proximity": route,
    }
    ordered = sorted(contributions, key=contributions.__getitem__, reverse=True)
    reasons = tuple(messages[name] for name in ordered if contributions[name] > 0)
    sample = feature.sampled_probability
    if reasons and sample.zero_hits:
        reasons += (f"The sample did not observe logic {sample.unobserved_value} across {sample.n_samples} draws.",)
    return reasons or ("No positive contribution from the configured ranking method.",)


def _regions(graph: NetlistGraph, flagged: list[FlaggedGate]) -> tuple[SuspiciousRegion, ...]:
    """Group adjacent shortlisted gates, preserving directed edges in each group."""
    remaining = {gate.net for gate in flagged}
    rank = {gate.net: index for index, gate in enumerate(flagged)}
    regions = []
    for gate in flagged:
        if gate.net not in remaining:
            continue
        remaining.remove(gate.net)
        component = [gate.net]
        frontier = [gate.net]
        while frontier:
            net = frontier.pop()
            neighbors = [node for node in graph.fan_in[net] + graph.fan_out[net] if node in remaining]
            remaining.difference_update(neighbors)
            frontier.extend(neighbors)
            component.extend(neighbors)
        nets = tuple(sorted(component, key=rank.__getitem__))
        component_set = set(component)
        edges = tuple(
            RegionEdge(source=source, target=target)
            for source in nets for target in sorted(graph.fan_out[source]) if target in component_set
        )
        regions.append(SuspiciousRegion(nets=nets, edges=edges))
    return tuple(regions)


def score_contributions(
    features: Mapping[str, RankingInputs], config: DetectorConfig, method: RankingMethod,
) -> dict[str, dict[str, float]]:
    """Score all gates before any shortlist or alarm threshold is applied."""
    if method not in ("rules", "rarity", "random"):
        raise ValueError(f"unknown ranking method {method!r}")
    rng = Random(config.seed)
    scores = {}
    for net in sorted(features):
        feature = features[net]
        if method == "random":
            contributions = {"random": rng.random()}
        elif method == "rarity":
            minority = feature.minority_probability
            contributions = {"rarity": 1 - 2 * minority if minority > 0 else 0.0}
        else:
            contributions = _rule_score(feature, config)
        scores[net] = contributions
    return scores


def total_score(contributions: dict[str, float]) -> float:
    """Combine the bounded weighted terms for a gate."""
    return min(sum(contributions.values()), 1.0)


def analyse(circuit: Circuit, config: DetectorConfig, *, method: RankingMethod = "rules") -> DetectionResult:
    """Produce a review shortlist using only the observed circuit and configuration."""
    graph = NetlistGraph(circuit)
    features = extract_features(graph, config)
    return rank_graph(graph, features, config, method)


def rank_graph(graph, features, config, method="rules"):
    """Reuse the same blind features when comparing ranking variants."""
    contributions = score_contributions(features, config, method)
    scores = {net: total_score(terms) for net, terms in contributions.items()}
    shortlist = sorted(scores, key=lambda net: (-scores[net], net))[:config.top_k]
    ordered = [
        FlaggedGate(
            net=net, score=scores[net], reasons=_reasons(features[net], contributions[net]),
            features=features[net], contributions=contributions[net],
        )
        for net in shortlist
    ]
    counts = Counter(feature.probability.method for feature in features.values())
    regions = _regions(graph, ordered)
    power = power_model(graph, features, regions, config)
    timing = timing_model(graph, features, regions)
    review = {}
    for gate in ordered:
        n, f = gate.net, gate.features
        activity = power["gates"][n]
        i = activity["region"]
        region = power["regions"][i]
        delay = timing["regions"][i]
        t = timing["nets"][n]
        reason = ("includes quiet logic with modeled leakage" if region["dormant"]
                  else "contains a near-critical path segment" if delay["near"]
                  else "groups adjacent shortlisted gates" if len(regions[i].nets) > 1
                  else "contains one shortlisted gate")
        review[n] = {
            "region": i + 1, "members": regions[i].nets,
            "why": f"Region {i + 1} {reason}. " + gate.reasons[0],
            "minority_probability": f.minority_probability, "gain_bits": f.rarity_gain_bits,
            "method": f.probability.method, "type": f.gate_type.value, "cone": f.cone_size,
            "reachable_outputs": f.reachable_outputs, "functional_influence": "not checked",
            "power_units": power["units"], "region_share": region["total_share"],
            "dormant": activity["dormant"], "power_outlier": activity["outlier"],
            "delay_units": timing["units"], "slack": t["slack"], "region_delay": delay["added_delay"],
            "timing_outlier": t["outlier"], "rare_at_output": t["rare_at_output"],
            "unusual_delay": delay["unusual_delay"],
        }
    return DetectionResult(
        circuit_id=graph.circuit.name,
        gates_examined=len(features),
        flagged=tuple(ordered),
        regions=regions,
        review=review, timing=timing,
        power=power,
        model_info=DetectionModelInfo(method=method, config=config),
        probability_methods={"exact": counts["exact"], "propagated": counts["propagated"], "sampled": len(features)},
    )
