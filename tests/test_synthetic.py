import json
import shutil
from hashlib import sha256

import pytest

from sentinel.benchmarks import DATA_DIR
from sentinel.cli import load_detector_config
from sentinel.eval.synthetic_evaluation import evaluate_synthetic
from sentinel.netlist import NetlistGraph, parse_bench
from sentinel.synthetic import build_synthetic_case


def test_builder_writes_separate_marked_labels_and_checks_clean_equivalence(tmp_path):
    result = build_synthetic_case(
        "c17", seed=2026, trigger_width=2, output_dir=tmp_path,
        verification_vectors=32,
    )
    raw = result["circuit"].read_bytes()
    labels = json.loads(result["labels"].read_bytes())
    circuit = parse_bench(raw.decode("utf-8"), name=labels["circuit_id"])
    graph = NetlistGraph(circuit)

    assert b"synthetic-evaluation" in raw
    assert sha256(raw).hexdigest() == labels["circuit_sha256"]
    assert labels["dataset_kind"] == "synthetic-evaluation"
    assert labels["base_circuit"] == "c17"
    assert labels["equivalence_group"] == "c17"
    assert labels["trigger"]["width"] == 2
    assert labels["trigger"]["probability"]["method"] in {"exact", "propagated", "sampled"}
    assert labels["verification"]["status"] == "passed"
    assert labels["verification"]["vectors_checked"] == 32
    assert len(labels["added_gates"]) == 2
    assert labels["payload"]["type"] == "XOR"
    assert all(graph.drivers[gate["net"]].type.value in {"AND", "XOR"} for gate in labels["added_gates"])
    assert not any(path.name.endswith(".labels.json") for path in tmp_path.glob("*.bench"))
    assert "exist only to evaluate SENTINEL" in (tmp_path / "README.md").read_text(encoding="utf-8")


def test_builder_rejects_out_of_scope_width_and_changed_base_bytes(tmp_path):
    with pytest.raises(ValueError, match="between 2 and 8"):
        build_synthetic_case("c17", seed=1, trigger_width=9, output_dir=tmp_path)

    copied = tmp_path / "iscas85"
    copied.mkdir()
    shutil.copyfile(DATA_DIR / "catalog.json", copied / "catalog.json")
    shutil.copyfile(DATA_DIR / "c17.bench", copied / "c17.bench")
    with (copied / "c17.bench").open("ab") as stream:
        stream.write(b"# changed\n")
    with pytest.raises(ValueError, match="do not match the pinned catalog"):
        build_synthetic_case("c17", seed=1, trigger_width=2, data_dir=copied, output_dir=tmp_path / "out")


def test_synthetic_evaluation_uses_grouped_clean_calibration_and_separate_labels(tmp_path):
    build_synthetic_case("c17", seed=11, trigger_width=2, output_dir=tmp_path, verification_vectors=8)
    build_synthetic_case("c432", seed=12, trigger_width=3, output_dir=tmp_path, verification_vectors=8)
    report = evaluate_synthetic(
        load_detector_config(None), synthetic_dir=tmp_path, resamples=32,
    )

    assert report["summary"]["cases"] == 2
    assert set(report["summary"]["equivalence_groups"]) == {"c17", "c432"}
    assert report["config"]["independent_benchmarks_mixed_in"] is False
    for method in report["methods"].values():
        assert {row["equivalence_group"] for row in method["per_case"]} == {"c17", "c432"}
        assert all(row["unknown_gates"] == 0 for row in method["per_case"])
        assert set(method["clean_calibration_cutoffs"]) >= {"c17", "c432"}

