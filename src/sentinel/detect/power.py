"""Label-blind switching and relative power estimates."""
from math import fsum, log
from statistics import median

import numpy as np

from sentinel.sim.packed import WORD_BITS, count_ones, evaluate_packed
from sentinel.sim.probability import BATCH_WORDS
from . import model_config as cfg

UNITS = "Relative units, model estimate, not measured power"


def robust_z(values):
    if not values:
        return {}
    center = median(values.values())
    scale = cfg.MAD_SCALE * median(abs(v - center) for v in values.values())
    return {k: (v - center) / scale if scale else 0. for k, v in values.items()}


def toggles(graph, samples, seed):
    """Count adjacent transitions including word and batch boundaries."""
    rng = np.random.PCG64(seed)
    gates = [graph.drivers[n] for n in graph.order if n in graph.drivers]
    counts = dict.fromkeys(graph.drivers, 0)
    previous = {}
    for start in range(0, samples + 1, BATCH_WORDS * WORD_BITS):
        size = min(samples + 1 - start, BATCH_WORDS * WORD_BITS)
        words = (size + WORD_BITS - 1) // WORD_BITS
        inputs = {n: rng.random_raw(words) for n in graph.circuit.inputs}
        values = evaluate_packed(gates, inputs)
        for net in counts:
            bits = values[net]
            shifted = bits << 1
            shifted[1:] |= bits[:-1] >> 63
            shifted[0] |= previous.get(net, bits[0] & 1)
            counts[net] += count_ones(bits ^ shifted, size)
            previous[net] = bits[-1] >> 63
    return {n: count / samples for n, count in counts.items()}


def totals(gates, nets, circuit=None):
    result = {k: fsum(gates[n][k] for n in nets) for k in ("dynamic", "leakage")}
    result["total"] = result["dynamic"] + result["leakage"]
    if circuit:
        for key in ("dynamic", "leakage", "total"):
            result[key + "_share"] = result[key] / circuit[key] if circuit[key] else None
    return result


def power_model(graph, features, regions, config):
    activity = toggles(graph, config.sample_count, config.seed)
    log_z = robust_z({n: log(max(rate, 1 / config.sample_count)) for n, rate in activity.items()})
    cone_z = robust_z({n: f.cone_size for n, f in features.items()})
    gates = {}
    for n, f in features.items():
        load, leakage_factor = cfg.POWER[f.gate_type.value]
        leakage = leakage_factor * f.fan_in
        rate = activity[n]
        p = f.probability.value
        expected = 2 * p * (1 - p)
        gates[n] = {
            "toggle": rate, "method": "sampled", "expected": expected,
            "expected_method": f.probability.method, "difference": abs(rate - expected),
            "dynamic": rate * load * (1 + cfg.FANOUT_LOAD * f.fan_out), "leakage": leakage,
            "dormant": rate <= cfg.MAX_ACTIVITY and f.cone_size >= cfg.MIN_CONE and leakage >= cfg.MIN_LEAKAGE,
            "log_toggle_z": log_z[n], "cone_z": cone_z[n],
            "outlier": max(abs(log_z[n]), abs(cone_z[n])),
        }
    circuit = totals(gates, gates)
    summaries = []
    for index, region in enumerate(regions):
        summary = totals(gates, region.nets, circuit)
        summary["dormant"] = any(gates[n]["dormant"] for n in region.nets)
        summaries.append(summary)
        for n in region.nets:
            gates[n]["region"] = index
    return {"units": UNITS, "pairs": config.sample_count, "gates": gates, "circuit": circuit,
            "regions": summaries, "disagreements": sorted(n for n, g in gates.items()
                                                        if g["difference"] > cfg.DISAGREEMENT)}
