"""Training-only clean alarm calibration and circuit-level uncertainty."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

import numpy as np


@dataclass(frozen=True)
class CleanCircuitResult:
    circuit_id: str
    equivalence_group: str
    threshold: float
    gates_scored: int
    flagged_gates: int
    gates_tied_at_threshold: int
    threshold_at_score_ceiling: bool


def alarm_threshold(training_group_maxima: Sequence[float], target: float) -> float:
    """Choose the lowest observed cutoff meeting the training group alarm budget."""
    if not training_group_maxima:
        raise ValueError("at least one clean training group is required")
    if not 0 <= target < 1:
        raise ValueError("training alarm target must be in [0, 1)")
    budget = int(Decimal(str(target)) * len(training_group_maxima))
    return sorted(training_group_maxima)[len(training_group_maxima) - budget - 1]


def summarize_clean(circuits: Sequence[CleanCircuitResult], *, resamples: int, seed: int) -> dict:
    """Bootstrap whole equivalence groups, then compute circuit-weighted metrics."""
    grouped: dict[str, list[CleanCircuitResult]] = defaultdict(list)
    for circuit in circuits:
        grouped[circuit.equivalence_group].append(circuit)
    clusters = np.array([
        [len(group), sum(row.flagged_gates > 0 for row in group), sum(row.flagged_gates for row in group)]
        for _, group in sorted(grouped.items())
    ])
    circuit_count, alarmed_count, flagged_count = clusters.sum(axis=0).tolist()
    rng = np.random.default_rng(seed)
    draws = rng.integers(len(clusters), size=(resamples, len(clusters)))
    totals = clusters[draws].sum(axis=1)
    alarm_fraction = totals[:, 1] / totals[:, 0]
    mean_flags = totals[:, 2] / totals[:, 0]
    return {
        "circuits": circuit_count,
        "groups": len(clusters),
        "alarmed_circuits": alarmed_count,
        "flagged_gates": flagged_count,
        "alarm_fraction": alarmed_count / circuit_count,
        "alarm_fraction_95ci": np.quantile(alarm_fraction, [.025, .975]).tolist(),
        "mean_flags_per_circuit": flagged_count / circuit_count,
        "mean_flags_per_circuit_95ci": np.quantile(mean_flags, [.025, .975]).tolist(),
    }
