"""Compare primary outputs for supplied vectors using two simulators."""

import json
from collections import Counter

from .netlist import NetlistGraph
from .schemas import (
    Circuit, VectorCase, VectorEvidence, VectorSuite, VerificationEvidence, VerificationStatus, VerificationSummary,
)
from .sim import evaluate_packed, evaluate_scalar, pack_vectors
from .sim.packed import WORD_BITS

_BATCH_CASES = 1024


def _unique_json_members(pairs: list[tuple[str, object]]) -> dict[str, object]:
    members = {}
    for key, value in pairs:
        if key in members:
            raise ValueError(f"duplicate JSON member {key!r} in vector suite")
        members[key] = value
    return members


def parse_vector_suite(contents: bytes) -> VectorSuite:
    """Parse the suite while rejecting ambiguous duplicate JSON keys."""
    return VectorSuite.model_validate(json.loads(contents, object_pairs_hook=_unique_json_members))


def _validate_ports(circuit: Circuit, suite: VectorSuite) -> None:
    if suite.circuit_id != circuit.name:
        raise ValueError(f"vector suite names circuit {suite.circuit_id!r} but the selected circuit is {circuit.name!r}")
    inputs = set(circuit.inputs)
    outputs = set(circuit.outputs)
    for case in suite.cases:
        missing = inputs - case.inputs.keys()
        unexpected = case.inputs.keys() - inputs
        if missing or unexpected:
            raise ValueError(
                f"{case.case_id} requires exactly the primary inputs. "
                f"Missing inputs {sorted(missing)}. Unexpected inputs {sorted(unexpected)}."
            )
        wrong_outputs = (case.expected_outputs or {}).keys() - outputs
        if wrong_outputs:
            raise ValueError(f"{case.case_id} names unknown primary outputs {sorted(wrong_outputs)}")


def _compare_outputs(case: VectorCase, scalar: dict[str, int], packed: dict[str, int]) -> VectorEvidence:
    disagreements = tuple(net for net in scalar if scalar[net] != packed[net])
    mismatches = ()
    status: VerificationStatus
    if disagreements:
        status = "simulator_disagreement"
    elif case.expected_outputs is None:
        status = "observed"
    else:
        mismatches = tuple(
            net for net, value in scalar.items()
            if net in case.expected_outputs and value != case.expected_outputs[net]
        )
        status = "output_mismatch" if mismatches else "passed"
    return VectorEvidence(
        case_id=case.case_id, inputs=case.inputs, expected_outputs=case.expected_outputs, status=status,
        scalar_outputs=scalar, packed_outputs=packed, mismatched_outputs=mismatches, simulator_disagreements=disagreements,
    )


def verify_vectors(circuit: Circuit, suite: VectorSuite) -> VerificationEvidence:
    """Check the primary outputs reached by each explicit input assignment."""
    _validate_ports(circuit, suite)
    graph = NetlistGraph(circuit)
    gates = [graph.drivers[net] for net in graph.order if net in graph.drivers]
    evidence = []
    for start in range(0, len(suite.cases), _BATCH_CASES):
        batch = suite.cases[start:start + _BATCH_CASES]
        words = evaluate_packed(gates, pack_vectors([case.inputs for case in batch], circuit.inputs))
        for index, case in enumerate(batch):
            scalar = evaluate_scalar(graph, case.inputs)
            word, bit = divmod(index, WORD_BITS)
            scalar_outputs = {net: scalar[net] for net in circuit.outputs}
            packed_outputs = {net: (int(words[net][word]) >> bit) & 1 for net in circuit.outputs}
            evidence.append(_compare_outputs(case, scalar_outputs, packed_outputs))

    counts = Counter(row.status for row in evidence)
    return VerificationEvidence(
        circuit_id=circuit.name, cases=tuple(evidence),
        summary=VerificationSummary(
            passed=counts["passed"], output_mismatch=counts["output_mismatch"],
            observed=counts["observed"], simulator_disagreement=counts["simulator_disagreement"],
        ),
    )
