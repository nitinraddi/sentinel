import json
from hashlib import sha256
from xml.etree import ElementTree

import pytest

from sentinel.cli import load_detector_config, main
from sentinel.eval.evaluation import _evaluate_method, evaluate
from sentinel.eval.metrics import CleanCircuitResult, alarm_threshold, summarize_clean


def test_training_threshold_handles_ties_and_honors_budget():
    assert alarm_threshold([.4, .1, .3, .2, .4], .4) == .3
    assert alarm_threshold([.1, .2, .4, .4], .25) == .4
    assert alarm_threshold([.1, .3, .2], 0) == .3
    assert alarm_threshold([.5] * 31 + [.75] * 29, .58) == .5


def test_held_out_scores_cannot_change_cutoff():
    cases = {
        "first": {"classification": "clean_benchmark", "equivalence_group": "same"},
        "second": {"classification": "clean_benchmark", "equivalence_group": "same"},
        "last": {"classification": "clean_benchmark", "equivalence_group": "held"},
    }
    folds = [{"held_out_group": "held", "train": ["first", "second"], "test": ["last"]}]
    scores = {"first": {"a": .3}, "second": {"b": .4}, "last": {"c": .99, "d": .4}}
    result = _evaluate_method("rules", cases, folds, scores, {}, score_ceiling=1, target=0, resamples=10, seed=2)
    assert result["calibration"][0]["training_group_maxima"] == {"same": .4}
    assert result["clean_circuits"][0]["threshold"] == .4
    assert result["clean_circuits"][0]["flagged_gates"] == 1
    assert result["clean_circuits"][0]["gates_tied_at_threshold"] == 1


def test_bootstrap_resamples_grouped_circuits_and_is_repeatable():
    rows = [
        CleanCircuitResult("c499", "shared", .5, 10, 3, 0, False),
        CleanCircuitResult("c1355", "shared", .5, 10, 3, 0, False),
        CleanCircuitResult("c17", "other", .5, 6, 0, 0, False),
    ]
    summary = summarize_clean(rows, resamples=1000, seed=42)
    assert summary == summarize_clean(rows[::-1], resamples=1000, seed=42)
    assert summary["alarm_fraction"] == pytest.approx(2 / 3)
    assert summary["mean_flags_per_circuit"] == 2
    assert summary["alarm_fraction_95ci"] == [0, 1]
    assert summary["mean_flags_per_circuit_95ci"] == [0, 3]


def test_smoke_eval_cli_writes_reproducible_artifacts(tmp_path):
    pytest.importorskip("matplotlib")
    args = ["eval", "--smoke", "--bootstrap", "20", "--output-dir", str(tmp_path)]
    assert main(args) == 0
    report = json.loads((tmp_path / "evaluation.json").read_text(encoding="utf-8"))
    assert set(report["cases"]) == {"c17", "c432", "c499", "c1355"}
    assert len(report["methods"]) == 6
    for method in report["methods"].values():
        assert method["clean_summary"]["circuits"] == 4
        assert method["reviewed_overlap"]["top_k_hits"] is None
        assert not any(row["held_out_group"] in row["training_group_maxima"] for row in method["calibration"])
        assert sum(row["threshold_at_score_ceiling"] for row in method["clean_circuits"]) == method["circuits_at_score_ceiling"]
    assert "Cutoff".lower() in (tmp_path / "REPORT.md").read_text(encoding="utf-8").lower()
    assert ElementTree.parse(tmp_path / "clean-false-alarms.svg").getroot().tag.endswith("}svg")
    initial = {path.name: sha256(path.read_bytes()).digest() for path in tmp_path.iterdir()}
    assert main(args) == 0
    assert initial == {path.name: sha256(path.read_bytes()).digest() for path in tmp_path.iterdir()}


def test_review_overlap_remains_separate_from_clean_metrics(tmp_path):
    contents = b"INPUT(a)\nINPUT(b)\nOUTPUT(z)\nz = OR(a,b)\n"
    (tmp_path / "circuits").mkdir()
    (tmp_path / "reviews").mkdir()
    (tmp_path / "circuits" / "case-a.bench").write_bytes(contents)
    (tmp_path / "reviews" / "case-a.review.json").write_text(json.dumps({
        "circuit_id": "case-a", "base_circuit": "c499", "circuit_sha256": sha256(contents).hexdigest(),
        "source": "Ordinary review fixture", "flagged_gates": ["z"],
    }), encoding="utf-8")
    report = evaluate(load_detector_config(None), review_dir=tmp_path, scope="smoke", resamples=20)
    clean = report["methods"]["rules"]["clean_summary"]
    overlap = report["methods"]["rules"]["reviewed_overlap"]
    assert clean["circuits"] == 4
    assert overlap["circuits"] == 1
    assert overlap["top_k_hits"] == {"5": 1, "10": 1, "20": 1}
    held = next(fold for fold in report["folds"] if fold["held_out_group"] == "c499-c1355")
    assert set(held["test"]) == {"c499", "c1355", "case-a"}
