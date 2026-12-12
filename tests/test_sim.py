from itertools import product
import random

import pytest

from sentinel.benchmarks import DATA_DIR, catalog
from sentinel.netlist import NetlistGraph, load_bench, parse_bench
from sentinel.sim import (
    evaluate_packed, evaluate_scalar, exact_probabilities, pack_vectors, propagated_probabilities,
    sampled_probabilities,
)
from sentinel.sim.packed import count_ones


def _gates(graph):
    return [graph.drivers[net] for net in graph.order if net in graph.drivers]


@pytest.mark.parametrize("name", catalog()["circuits"])
def test_packed_matches_scalar_for_every_benchmark(name):
    circuit = load_bench(DATA_DIR / f"{name}.bench")
    graph = NetlistGraph(circuit)
    rng = random.Random(2026)
    vectors = [{net: rng.randrange(2) for net in circuit.inputs} for _ in range(67)]
    packed = evaluate_packed(_gates(graph), pack_vectors(vectors, circuit.inputs))
    for index, vector in enumerate(vectors):
        scalar = evaluate_scalar(graph, vector)
        assert all(int(packed[net][index // 64]) >> (index % 64) & 1 == bit for net, bit in scalar.items())


def test_c17_exact_and_reconvergence():
    graph = NetlistGraph(load_bench(DATA_DIR / "c17.bench"))
    exact = exact_probabilities(graph)
    assert {net: exact[net].value for net in graph.drivers} == {
        "10": .75, "11": .75, "16": .625, "19": .625, "22": .5625, "23": .5625,
    }
    assert propagated_probabilities(graph)["22"].value == .53125
    for net in graph.order:
        outcomes = [
            evaluate_scalar(graph, dict(zip(graph.circuit.inputs, bits)))[net]
            for bits in product((0, 1), repeat=len(graph.circuit.inputs))
        ]
        assert exact[net].value == sum(outcomes) / len(outcomes)


def test_gate_truth_tables_and_exact_cones():
    circuit = parse_bench("""INPUT(a)
INPUT(b)
INPUT(c)
INPUT(d)
OUTPUT(xor)
OUTPUT(xnor)
OUTPUT(pass)
xor = XOR(a,b,c)
xnor = XNOR(a,b,c)
pass = BUFF(d)
""")
    graph = NetlistGraph(circuit)
    vectors = [dict(zip(circuit.inputs, bits)) for bits in product((0, 1), repeat=4)]
    packed = evaluate_packed(_gates(graph), pack_vectors(vectors, circuit.inputs))
    for index, vector in enumerate(vectors):
        parity = (vector["a"] + vector["b"] + vector["c"]) % 2
        expected = {"xor": parity, "xnor": 1 - parity, "pass": vector["d"]}
        for net, bit in expected.items():
            assert evaluate_scalar(graph, vector)[net] == bit
            assert int(packed[net][0]) >> index & 1 == bit
    assert count_ones(packed["xnor"], len(vectors)) == 8
    assert set(exact_probabilities(graph, max_inputs=1)) == {"a", "b", "c", "d", "pass"}
    assert exact_probabilities(graph, max_inputs=3, nets=["xor", "xnor"]) == {
        net: exact_probabilities(graph)[net] for net in ("xor", "xnor")
    }


@pytest.mark.parametrize("width", [18, 24])
def test_multibatch_enumeration_crosses_word_index_bits(width):
    inputs = [f"x{i}" for i in range(width)]
    declarations = "\n".join(f"INPUT({net})" for net in inputs)
    graph = NetlistGraph(parse_bench(f"{declarations}\nOUTPUT(z)\nz=AND({','.join(inputs)})"))
    assert exact_probabilities(graph, nets=["z"])["z"].value == 1 / 2**width


def test_sampled_unseen_states_are_reported_with_resolution():
    graph = NetlistGraph(parse_bench("INPUT(a)\nOUTPUT(z)\nOUTPUT(o)\nz=XOR(a,a)\no=XNOR(a,a)"))
    sampled = sampled_probabilities(graph, n_samples=65)
    assert sampled == sampled_probabilities(graph, n_samples=65)
    assert sampled["z"].value is None and sampled["z"].unobserved_value == 1
    assert sampled["o"].value is None and sampled["o"].unobserved_value == 0
    assert sampled["z"].zero_hits and sampled["o"].n_samples == 65
    assert exact_probabilities(graph)["z"].display() == "0"
    assert propagated_probabilities(graph)["o"].value == 1


def test_probability_engines_agree_on_independent_primary_inputs():
    graph = NetlistGraph(parse_bench("INPUT(a)\nINPUT(b)\nINPUT(c)\nOUTPUT(z)\nz=NOR(a,b,c)"))
    assert exact_probabilities(graph)["z"].value == propagated_probabilities(graph)["z"].value == .125
    assert sampled_probabilities(graph, n_samples=16384)["z"].value == pytest.approx(.125, abs=.015)


def test_scalar_requires_a_complete_binary_vector():
    graph = NetlistGraph(parse_bench("INPUT(a)\nOUTPUT(z)\nz=NOT(a)"))
    with pytest.raises(ValueError, match="binary"):
        evaluate_scalar(graph, {"a": 2})
