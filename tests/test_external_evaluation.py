import csv
from hashlib import sha256
import json

import pytest

from sentinel.cli import main
from sentinel.eval.dataset import build_dataset
from sentinel.eval.detection_metrics import HeldOutCase, summarize_detection


def _write_tables(path, *, gate_count=2, group="c499-c1355", labels=None):
    tables = {
        "cases.csv": [
            ("case_id", "base_circuit", "equivalence_group", "gate_count", "source_url", "version", "source_sha256", "usage_terms"),
            ("review-a", "c499", group, gate_count, "https://example.invalid/research", "test-fixture", "0" * 64, "test only"),
        ],
        "gates.csv": [
            ("case_id", "gate_id", "minority_probability", "rarity_gain_bits", "distance_to_output"),
            ("review-a", "wire1", .125, 1, 0), ("review-a", "wire2", .25, 0, ""),
        ],
    }
    for name, rows in tables.items():
        with (path / name).open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerows(rows)
    digest = sha256((path / "gates.csv").read_bytes()).hexdigest()
    judgments = [("review-a", "wire1", "positive"), ("review-a", "wire2", "negative")] if labels is None else labels
    with (path / "labels.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("case_id", "gate_id", "label", "gates_sha256"))
        writer.writerows((*row, digest) for row in judgments)


def test_manifest_carries_verified_table_hashes_and_groups_without_labels(tmp_path):
    _write_tables(tmp_path)
    manifest = build_dataset(external_dir=tmp_path)
    case = manifest["cases"]["review-a"]
    assert not {"labels", "flagged_gates", "gates", "circuit_path"} & case.keys()
    assert case["gate_count"] == 2 and case["classification"] == "external_features"
    assert manifest["summary"]["external_feature_circuits"] == 1
    expected = sha256((tmp_path / "labels.csv").read_bytes()).hexdigest()
    assert manifest["external_input_sha256"]["labels.csv"] == expected
    held = next(fold for fold in manifest["folds"] if fold["held_out_group"] == "c499-c1355")
    assert set(held["test"]) == {"review-a", "c499", "c1355"}

    _write_tables(tmp_path, labels=[("review-a", "wire2", "positive")])
    changed = build_dataset(external_dir=tmp_path)
    assert changed["cases"]["review-a"]["feature_sha256"] == case["feature_sha256"]
    assert changed["external_input_sha256"]["labels.csv"] != expected


@pytest.mark.parametrize(("kwargs", "message"), [
    ({"gate_count": 3}, "expected 3"),
    ({"group": "split-c499"}, "must use equivalence group 'c499-c1355'"),
    ({"labels": [("review-a", "not-in-features", "positive")]}, "unknown gate"),
    ({"labels": [("review-a", "wire1", "positive"), ("review-a", "wire1", "negative")]}, "duplicate annotations"),
])
def test_invalid_external_tables_fail_validation(tmp_path, kwargs, message):
    _write_tables(tmp_path, **kwargs)
    with pytest.raises(ValueError, match=message):
        build_dataset(external_dir=tmp_path)


def test_feature_edits_invalidate_independent_annotations(tmp_path):
    _write_tables(tmp_path)
    gates = tmp_path / "gates.csv"
    gates.write_bytes(gates.read_bytes().replace(b",0.125,", b",0.126,"))
    with pytest.raises(ValueError, match="annotation checksum does not match"):
        build_dataset(external_dir=tmp_path)


def test_adjudicated_average_precision_groups_tied_scores():
    case = HeldOutCase("case", "group", {"a": .9, "b": .9, "c": .8, "d": .1, "e": .95}, {
        "a": "positive", "b": "negative", "c": "positive", "d": "negative", "e": "unknown",
    }, .85)
    metrics = summarize_detection([case], resamples=30, seed=12)["node_metrics"]
    assert metrics["unknown_gates_excluded"] == 1
    assert metrics["adjudicated_gates"] == 4
    assert metrics["confusion"] == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}
    assert metrics["average_precision"] == pytest.approx(7 / 12)
    for metric in ("precision", "recall", "f1"):
        assert metrics[metric] == {"value": .5, "interval_95": None}


def test_top_k_ranks_unknowns_and_resamples_positive_groups():
    early = HeldOutCase("early", "a", {"p": .9}, {"p": "positive"}, .9)
    late = HeldOutCase("late", "b", {"p": .1, **{f"unknown{i}": .9 for i in range(5)}}, {"p": "positive"}, .9)
    negative = HeldOutCase("negative", "c", {"n": 0}, {"n": "negative"}, .9)
    result = summarize_detection([early, late, negative], resamples=600, seed=8)
    assert result["per_case"][1]["best_confirmed_rank"] == 6
    assert result["top_k"]["by_k"]["5"] == {"hits": 1, "fraction": .5, "interval_95": [0.0, 1.0]}
    assert result["top_k"]["by_k"]["10"]["hits"] == 2
    assert result["top_k"]["eligible_groups"] == 2
    assert result["node_metrics"]["recall"]["value"] == 0


def test_positive_only_judgments_leave_negative_dependent_metrics_undefined():
    case = HeldOutCase("case", "group", {"p": .9, "u": .95}, {"p": "positive"}, .1)
    metrics = summarize_detection([case], resamples=30, seed=5)["node_metrics"]
    assert metrics["recall"]["value"] == 1
    assert metrics["precision"]["value"] is None
    assert metrics["f1"]["value"] is None
    assert metrics["average_precision"] is None


def test_external_cli_preserves_training_only_thresholds_and_clean_counts(tmp_path):
    pytest.importorskip("matplotlib")
    _write_tables(tmp_path)
    output = tmp_path / "reports"
    assert main(["eval", "--smoke", "--external-dir", str(tmp_path), "--bootstrap", "16", "--output-dir", str(output)]) == 0
    report = json.loads((output / "evaluation.json").read_bytes())
    assert set(report["external_input_sha256"]) == {"cases.csv", "gates.csv", "labels.csv"}
    for result in report["methods"].values():
        fold = next(fold for fold in result["calibration"] if fold["held_out_group"] == "c499-c1355")
        assert set(fold["training_group_maxima"]) == {"c17", "c432"}
        external = result["external_detection"]
        assert external["per_case"][0]["threshold"] == fold["threshold"]
        assert result["clean_summary"]["circuits"] == 4
        assert external["top_k"]["by_k"]["5"]["interval_95"] is None
    assert "Independent gate-level detection" in (output / "REPORT.md").read_text(encoding="utf-8")
