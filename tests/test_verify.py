import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

from sentinel import verify
from sentinel.benchmarks import DATA_DIR
from sentinel.cli import main
from sentinel.netlist import load_bench, parse_bench
from sentinel.schemas import VectorCase, VectorSuite, VerificationEvidence

_C17_SUITE = Path("data/checks/c17-vectors.json")


def test_c17_checks_known_primary_outputs():
    circuit = load_bench(DATA_DIR / "c17.bench")
    suite = verify.parse_vector_suite(_C17_SUITE.read_bytes())
    evidence = verify.verify_vectors(circuit, suite)
    assert evidence.summary.passed == len(suite.cases)
    assert evidence.summary.simulator_disagreement == 0
    assert {tuple(case.scalar_outputs.values()) for case in evidence.cases} == {(0, 0), (0, 1), (1, 0), (1, 1)}
    assert all(case.scalar_outputs == case.packed_outputs for case in evidence.cases)


def test_partial_expectations_and_observations_are_distinct():
    circuit = parse_bench("INPUT(a)\nOUTPUT(a)\nOUTPUT(b)\nb=NOT(a)", name="circuit")
    cases = (
        VectorCase(case_id="assertion-pass", inputs={"a": 1}, expected_outputs={"a": 1}),
        VectorCase(case_id="assertion-fail", inputs={"a": 1}, expected_outputs={"b": 1}),
        VectorCase(case_id="observation", inputs={"a": 1}),
    )
    report = verify.verify_vectors(circuit, VectorSuite(circuit_id="circuit", cases=cases))
    assert [case.status for case in report.cases] == ["passed", "output_mismatch", "observed"]
    assert report.cases[1].mismatched_outputs == ("b",)
    assert report.summary.model_dump() == {"passed": 1, "output_mismatch": 1, "observed": 1, "simulator_disagreement": 0}


@pytest.mark.parametrize("invalid", [True, "1", 1.0, 2, -1])
def test_vector_bits_require_integers(invalid):
    with pytest.raises(ValueError, match="inputs.a"):
        VectorCase(case_id="vector", inputs={"a": invalid})


@pytest.mark.parametrize(
    ("circuit_id", "inputs", "expected_outputs", "message"),
    [
        ("different", {"a": 0}, None, "vector suite names circuit"),
        ("circuit", {}, None, "Missing inputs"),
        ("circuit", {"a": 0, "b": 1}, None, "Unexpected inputs"),
        ("circuit", {"a": 0}, {"a": 1}, "unknown primary outputs"),
    ],
)
def test_wrong_circuits_and_ports_are_rejected(circuit_id, inputs, expected_outputs, message):
    circuit = parse_bench("INPUT(a)\nOUTPUT(b)\nb=NOT(a)")
    case = VectorCase(case_id="vector", inputs=inputs, expected_outputs=expected_outputs)
    with pytest.raises(ValueError, match=message):
        verify.verify_vectors(circuit, VectorSuite(circuit_id=circuit_id, cases=(case,)))


def test_duplicate_case_ids_are_rejected():
    case = VectorCase(case_id="vector", inputs={"a": 0})
    with pytest.raises(ValueError, match="must be unique"):
        VectorSuite(circuit_id="circuit", cases=(case, case))


def test_duplicate_json_members_are_rejected():
    with pytest.raises(ValueError, match="duplicate JSON member 'a'"):
        verify.parse_vector_suite(b'{"circuit_id":"circuit","cases":[{"case_id":"test","inputs":{"a":0,"a":1}}]}')


def test_multiple_words_and_batches_keep_case_alignment(monkeypatch):
    monkeypatch.setattr(verify, "_BATCH_CASES", 65)
    circuit = parse_bench("INPUT(a)\nOUTPUT(b)\nb=NOT(a)")
    cases = tuple(
        VectorCase(case_id=f"vector-{index}", inputs={"a": bit}, expected_outputs={"b": 1 - bit})
        for index, bit in enumerate((index // 2) % 2 for index in range(130))
    )
    report = verify.verify_vectors(circuit, VectorSuite(circuit_id="circuit", cases=cases))
    assert report.summary.passed == len(cases)
    assert [row.case_id for row in report.cases] == [case.case_id for case in cases]


def test_simulator_disagreement_keeps_both_outputs(monkeypatch):
    original = verify.evaluate_packed

    def simulate_with_test_error(gates, inputs):
        result = original(gates, inputs)
        result["b"] = result["b"] ^ np.uint64(1)
        return result

    monkeypatch.setattr(verify, "evaluate_packed", simulate_with_test_error)
    circuit = parse_bench("INPUT(a)\nOUTPUT(b)\nb=NOT(a)")
    case = VectorCase(case_id="vector", inputs={"a": 0}, expected_outputs={"b": 0})
    report = verify.verify_vectors(circuit, VectorSuite(circuit_id="circuit", cases=(case,)))
    observed = report.cases[0]
    assert observed.status == "simulator_disagreement"
    assert observed.scalar_outputs == {"b": 1}
    assert observed.packed_outputs == {"b": 0}
    assert observed.simulator_disagreements == ("b",)
    assert not observed.mismatched_outputs


def test_cli_retains_mismatch_evidence_and_source_fingerprints(tmp_path):
    payload = json.loads(_C17_SUITE.read_bytes())
    payload["cases"][0]["expected_outputs"]["22"] = 1
    suite = tmp_path / "suite.json"
    suite.write_text(json.dumps(payload), encoding="utf-8")
    output = tmp_path / "evidence.json"
    assert main(["verify", "c17", "--vectors", str(suite), "--output", str(output)]) == 1
    report = json.loads(output.read_bytes())
    evidence = VerificationEvidence.model_validate(report["evidence"])
    assert evidence.summary.output_mismatch == 1
    assert evidence.cases[0].mismatched_outputs == ("22",)
    assert report["config"]["circuit_sha256"] == sha256((DATA_DIR / "c17.bench").read_bytes()).hexdigest()
    assert report["config"]["vectors_sha256"] == sha256(suite.read_bytes()).hexdigest()


def test_cli_will_not_overwrite_its_inputs(tmp_path):
    suite = tmp_path / "suite.json"
    original = _C17_SUITE.read_bytes()
    suite.write_bytes(original)
    with pytest.raises(SystemExit) as exc:
        main(["verify", "c17", "--vectors", str(suite), "--output", str(suite)])
    assert exc.value.code == 2
    assert suite.read_bytes() == original
