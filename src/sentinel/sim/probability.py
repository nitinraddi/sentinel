"""Compute P(1) under independent, uniformly random primary inputs."""

from collections import Counter, defaultdict
from collections.abc import Iterable
from math import prod

import numpy as np

from sentinel.netlist import NetlistGraph
from sentinel.schemas import GateType, Probability

from .packed import WORD_BITS, WORD_MASK, Words, count_ones, evaluate_packed

MAX_EXACT_INPUTS = 24
DEFAULT_SEED = 2026
BATCH_WORDS = 2048


def input_support(graph: NetlistGraph) -> dict[str, int]:
    """Represent the structural primary inputs of every net as bit masks."""
    support = {net: 1 << bit for bit, net in enumerate(graph.circuit.inputs)}
    for net in graph.order:
        if net in graph.drivers:
            mask = 0
            for source in graph.fan_in[net]:
                mask |= support[source]
            support[net] = mask
    return support


def _exhaustive_words(indices: Words, bit: int) -> Words:
    if bit < 6:
        pattern = sum(((vector >> bit) & 1) << vector for vector in range(WORD_BITS))
        return np.full(indices.shape, pattern, dtype=np.uint64)
    return ((indices >> (bit - 6)) & 1) * WORD_MASK


def exact_probabilities(
    graph: NetlistGraph, *, max_inputs: int = MAX_EXACT_INPUTS, nets: Iterable[str] | None = None,
) -> dict[str, Probability]:
    """Enumerate supported fan-in cones, batching nets with the same support."""
    if not 1 <= max_inputs <= MAX_EXACT_INPUTS:
        raise ValueError(f"exact input limit must be between 1 and {MAX_EXACT_INPUTS}")
    support = input_support(graph)
    groups: dict[int, list[str]] = defaultdict(list)
    entire_circuit = (1 << len(graph.circuit.inputs)) - 1 if len(graph.circuit.inputs) <= max_inputs else None
    for net in graph.order if nets is None else dict.fromkeys(nets):
        mask = support[net]
        if mask.bit_count() <= max_inputs:
            key = mask if entire_circuit is None else entire_circuit
            groups[key].append(net)

    probabilities = {}
    for mask, targets in groups.items():
        inputs = [net for bit, net in enumerate(graph.circuit.inputs) if mask & (1 << bit)]
        gate_nets = set().union(*(graph.ancestors(net) for net in targets))
        gates = [graph.drivers[net] for net in graph.order if net in gate_nets and net in graph.drivers]
        total = 1 << len(inputs)
        words = (total + WORD_BITS - 1) // WORD_BITS
        ones = dict.fromkeys(targets, 0)
        for start in range(0, words, BATCH_WORDS):
            stop = min(start + BATCH_WORDS, words)
            indices = np.arange(start, stop, dtype=np.uint64)
            assignments = {net: _exhaustive_words(indices, bit) for bit, net in enumerate(inputs)}
            values = evaluate_packed(gates, assignments)
            size = min(total, stop * WORD_BITS) - start * WORD_BITS
            for net in targets:
                ones[net] += count_ones(values[net], size)
        probabilities.update({net: Probability(value=hits / total, method="exact") for net, hits in ones.items()})
    return probabilities


def propagated_probabilities(graph: NetlistGraph) -> dict[str, Probability]:
    """Combine gate-input marginals under a local independence approximation."""
    values = dict.fromkeys(graph.circuit.inputs, 0.5)
    for net in graph.order:
        gate = graph.drivers.get(net)
        if gate is None:
            continue
        inputs = [values[source] for source in graph.fan_in[net]]
        match gate.type:
            case GateType.AND | GateType.NAND:
                value = prod(inputs)
            case GateType.OR | GateType.NOR:
                value = 1 - prod(1 - upstream for upstream in inputs)
            case GateType.XOR | GateType.XNOR:
                odd = [values[source] for source, pins in Counter(gate.inputs).items() if pins % 2]
                value = (1 - prod(1 - 2 * upstream for upstream in odd)) / 2
            case GateType.NOT | GateType.BUFF:
                value = inputs[0]
        if gate.type in (GateType.NAND, GateType.NOR, GateType.XNOR, GateType.NOT):
            value = 1 - value
        values[net] = value
    return {net: Probability(value=value, method="propagated") for net, value in values.items()}


def sampled_probabilities(
    graph: NetlistGraph, *, n_samples: int, seed: int = DEFAULT_SEED,
) -> dict[str, Probability]:
    """Count signal states across a reproducible random sample in bounded batches."""
    if n_samples <= 0:
        raise ValueError("sample count must be positive")
    rng = np.random.Generator(np.random.PCG64(seed))
    gates = [graph.drivers[net] for net in graph.order if net in graph.drivers]
    ones = dict.fromkeys(graph.order, 0)
    for start in range(0, n_samples, BATCH_WORDS * WORD_BITS):
        size = min(n_samples - start, BATCH_WORDS * WORD_BITS)
        count = (size + WORD_BITS - 1) // WORD_BITS
        assignments = {net: rng.bit_generator.random_raw(count) for net in graph.circuit.inputs}
        values = evaluate_packed(gates, assignments)
        for net, words in values.items():
            ones[net] += count_ones(words, size)

    results = {}
    for net, hits in ones.items():
        missing = {0: 1, n_samples: 0}.get(hits)
        results[net] = Probability(
            value=hits / n_samples if missing is None else None,
            method="sampled",
            n_samples=n_samples,
            zero_hits=missing is not None,
            unobserved_value=missing,
        )
    return results
