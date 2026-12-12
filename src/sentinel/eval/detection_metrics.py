"""Measure gate ranking against explicitly adjudicated external labels."""

from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .external_data import Label

TOP_K = (5, 10, 20)
_CONFUSION_KEYS = {(True, True): "tp", (True, False): "fn", (False, True): "fp", (False, False): "tn"}


@dataclass(frozen=True)
class HeldOutCase:
    case_id: str
    group: str
    scores: dict[str, float]
    labels: dict[str, Label]
    threshold: float


def _interval(values: Sequence[float]) -> list[float] | None:
    return np.quantile(values, [.025, .975]).tolist() if len(values) else None


def _node_rates(tp: int, fp: int, fn: int, tn: int) -> dict[str, float | None]:
    positives, negatives = tp + fn, fp + tn
    two_classes = positives > 0 and negatives > 0
    return {
        "precision": tp / (tp + fp) if two_classes and tp + fp else None,
        "recall": tp / positives if positives else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if two_classes else None,
    }


def _average_precision(judgments: list[tuple[float, bool]]) -> float | None:
    positives = sum(label for _, label in judgments)
    if not 0 < positives < len(judgments):
        return None
    labels_at_score: dict[float, list[int]] = defaultdict(lambda: [0, 0])
    for score, positive in judgments:
        labels_at_score[score][0] += 1
        labels_at_score[score][1] += positive
    seen = found = 0
    weighted_precision = 0.0
    for score in sorted(labels_at_score, reverse=True):
        count, hits = labels_at_score[score]
        seen += count
        found += hits
        weighted_precision += hits * (found / seen)
    return weighted_precision / positives


def _summarize_top_k(rows: list[dict], *, resamples: int, seed: int) -> dict:
    groups: dict[str, list[int]] = defaultdict(lambda: [0] * (1 + len(TOP_K)))
    for row in rows:
        rank = row["best_confirmed_rank"]
        if rank is None:
            continue
        counts = groups[row["equivalence_group"]]
        counts[0] += 1
        for index, k in enumerate(TOP_K, start=1):
            counts[index] += rank <= k
    if not groups:
        return {"eligible_cases": 0, "eligible_groups": 0, "by_k": None}
    clusters = np.array([counts for _, counts in sorted(groups.items())])
    totals = clusters.sum(axis=0)
    rates = None
    if len(clusters) > 1:
        draws = np.random.default_rng(seed).integers(len(clusters), size=(resamples, len(clusters)))
        sampled = clusters[draws].sum(axis=1)
        rates = sampled[:, 1:] / sampled[:, :1]
    return {
        "eligible_cases": int(totals[0]), "eligible_groups": len(groups),
        "by_k": {
            str(k): {"hits": int(totals[index + 1]), "fraction": float(totals[index + 1] / totals[0]),
                     "interval_95": _interval(rates[:, index]) if rates is not None else None}
            for index, k in enumerate(TOP_K)
        },
    }


def summarize_detection(cases: Sequence[HeldOutCase], *, resamples: int, seed: int) -> dict:
    """Pool adjudicated gate metrics and bootstrap by whole equivalence groups."""
    rows = []
    group_counts: dict[str, Counter] = defaultdict(Counter)
    judgments = []
    for case in cases:
        ranked = sorted(case.scores, key=lambda gate: (-case.scores[gate], gate))
        first_positive = next((rank for rank, gate in enumerate(ranked, start=1) if case.labels.get(gate) == "positive"), None)
        counts = Counter()
        for gate, score in case.scores.items():
            label = case.labels.get(gate, "unknown")
            if label == "unknown":
                counts["unknown"] += 1
                continue
            positive = label == "positive"
            predicted = score > case.threshold
            counts[_CONFUSION_KEYS[positive, predicted]] += 1
            judgments.append((score, positive))
        if len(ranked) > counts["unknown"]:
            group_counts[case.group].update(counts)
        rows.append({
            "case_id": case.case_id, "equivalence_group": case.group, "threshold": case.threshold,
            "gates_ranked": len(ranked), "unknown_gates": counts["unknown"], "best_confirmed_rank": first_positive,
            "confirmed_positive_gates": counts["tp"] + counts["fn"], "confirmed_negative_gates": counts["tn"] + counts["fp"],
            "confirmed_positives_at_or_below_cutoff": counts["fn"],
        })

    columns = ("tp", "fp", "fn", "tn")
    clusters = np.asarray([[counts[key] for key in columns] for _, counts in sorted(group_counts.items())])
    totals = clusters.sum(axis=0).tolist() if len(clusters) else [0, 0, 0, 0]
    metrics = _node_rates(*totals)
    samples: dict[str, list[float]] = defaultdict(list)
    if len(clusters) > 1:
        draws = np.random.default_rng(seed).integers(len(clusters), size=(resamples, len(clusters)))
        for sample in clusters[draws].sum(axis=1).tolist():
            for metric, value in _node_rates(*sample).items():
                if value is not None:
                    samples[metric].append(value)
    top_k = _summarize_top_k(rows, resamples=resamples, seed=seed)
    return {
        "status": "measured" if top_k["eligible_cases"] else "not run",
        "top_k": top_k,
        "node_metrics": {
            "adjudicated_gates": sum(totals), "adjudicated_groups": len(group_counts),
            "unknown_gates_excluded": sum(row["unknown_gates"] for row in rows),
            "confusion": dict(zip(columns, totals)),
            **{name: {"value": value, "interval_95": _interval(samples[name]) if value is not None else None}
               for name, value in metrics.items()},
            "average_precision": _average_precision(judgments),
        },
        "per_case": rows,
    }
