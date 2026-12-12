import json
from hashlib import sha256
from xml.etree import ElementTree

import pytest

from sentinel.benchmarks import DATA_DIR
from sentinel.cli import load_detector_config, main
from sentinel.eval.scalability import profile_suite


def test_profile_has_all_operations_on_a_verified_clean_fixture():
    config = load_detector_config(None).model_copy(update={"sample_count": 64})
    report = profile_suite(config, circuit_names=("c17",), vector_count=64, repeats=2)
    row, = report["circuits"]
    assert row["sha256"] == sha256((DATA_DIR / "c17.bench").read_bytes()).hexdigest()
    assert row["gates"] == 6
    assert set(row["operations"]) == {"parse", "packed", "sampling", "ranking", "power", "timing"}
    assert all(len(op["elapsed_ns"]) == 2 for op in row["operations"].values())
    assert all(op["peak_traced_bytes"] > 0 for op in row["operations"].values())
    assert "flagged_gate_check" in report["not_run"]


def test_profile_rejects_a_partial_word():
    with pytest.raises(ValueError, match="multiple"):
        profile_suite(load_detector_config(None), vector_count=65)


def test_profile_cli_writes_json_and_a_chart(tmp_path):
    pytest.importorskip("matplotlib")
    args = ["profile", "--circuit", "c17", "--vectors", "64", "--repeats", "1", "--output-dir", str(tmp_path)]
    assert main(args) == 0
    data = json.loads((tmp_path / "scalability.json").read_bytes())
    assert data["config"]["vector_count"] == 64
    assert ElementTree.parse(tmp_path / "scalability.svg").getroot().tag.endswith("}svg")
