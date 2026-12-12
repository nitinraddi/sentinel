"""Combinational timing in relative model units."""
from collections import Counter, defaultdict
from statistics import median

from . import model_config as cfg
from .power import robust_z


def region_timing(graph, nets, rows, critical, peers):
    members = set(nets)
    cost = {}
    for n in graph.order:
        prior = max((cost[p] for p in graph.fan_in[n]), default=0)
        cost[n] = prior + (rows[n]["delay"] if n in members else 0)
    added = max(cost[n] for n in graph.circuit.outputs)
    slacks = [rows[n]["slack"] for n in members if rows[n]["slack"] is not None]
    slack = min(slacks, default=None)
    peer = median(peers[graph.drivers[n].type] for n in members)
    return {"added_delay": added, "slack": slack,
            "longest_through": critical - slack if slack is not None else None,
            "near": any(rows[n]["near"] for n in members),
            "peer_delay": peer, "unusual_delay": cfg.PEER_MULTIPLE * peer <= added <= cfg.SMALL_FRACTION * critical}


def timing_model(graph, features, regions):
    outputs = set(graph.circuit.outputs)
    delays, arrival, predecessor = {}, {}, {}
    by_type = defaultdict(list)
    for n in graph.order:
        if n not in graph.drivers:
            delays[n] = arrival[n] = 0
            continue
        kind = graph.drivers[n].type
        delays[n] = cfg.DELAY[kind.value] + cfg.LOAD_TICKS * len(graph.fan_out[n])
        by_type[kind].append(delays[n] / cfg.TICKS)
        predecessor[n] = max(graph.fan_in[n], key=lambda p: (arrival[p], p))
        arrival[n] = arrival[predecessor[n]] + delays[n]
    end = max(outputs, key=lambda n: (arrival[n], n))
    critical = arrival[end]
    path = [end]
    while path[-1] in predecessor:
        path.append(predecessor[path[-1]])
    tail = {}
    for n in reversed(graph.order):
        options = [delays[c] + tail[c] for c in graph.fan_out[n] if c in tail]
        if n in outputs:
            options.append(0)
        if options:
            tail[n] = max(options)

    # Keep only prefix lengths that can still finish inside the near-critical band.
    threshold = critical - int(critical * cfg.NEAR_FRACTION)
    counts, rows = {}, {}
    path_count = 0
    for n in graph.order:
        hist = Counter()
        if n in tail and arrival[n] + tail[n] >= threshold:
            if not graph.fan_in[n]:
                hist[0] = 1
            for p in graph.fan_in[n]:
                for length, count in counts[p].items():
                    if length + delays[n] + tail[n] >= threshold:
                        hist[length + delays[n]] += count
        counts[n] = hist
        if n in outputs:
            path_count += sum(count for length, count in hist.items() if length >= threshold)
        required = critical - tail[n] if n in tail else None
        rows[n] = {
            "arrival": arrival[n] / cfg.TICKS, "delay": delays[n] / cfg.TICKS,
            "required": required / cfg.TICKS if required is not None else None,
            "slack": (required - arrival[n]) / cfg.TICKS if required is not None else None,
            "near": bool(hist),
            "rare_at_output": n in outputs and any(
                p in features and 0 < features[p].minority_probability <= cfg.RARE_INPUT
                for p in graph.fan_in[n]),
        }
    z = robust_z({n: rows[n]["slack"] for n in graph.drivers if n in tail})
    for n, row in rows.items():
        row["slack_z"] = z.get(n)
        row["outlier"] = abs(z.get(n, 0)) >= cfg.OUTLIER_Z
    peers = {k.value: median(v) for k, v in by_type.items()}
    delay = critical / cfg.TICKS
    return {"units": "Relative delay units, model estimate", "critical_delay": delay,
            "critical_path": path[::-1], "near_paths": str(path_count), "nets": rows,
            "peer_delays": peers, "regions": [
                region_timing(graph, region.nets, rows, delay, peers) for region in regions
            ]}
