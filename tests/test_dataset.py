import json
from hashlib import sha256
from pathlib import Path

import pytest

from sentinel.benchmarks import DATA_DIR, catalog
from sentinel.cli import main
from sentinel.eval.dataset import build_dataset


def _review(root: Path, name: str = "case-a", *, contents: bytes | None = None, **changes) -> Path:
    if contents is None:
        contents = b"INPUT(a)\nINPUT(b)\nOUTPUT(z)\nz = XOR(a,b)\n"
    (root / "circuits").mkdir(exist_ok=True)
    (root / "reviews").mkdir(exist_ok=True)
    (root / "circuits" / f"{name}.bench").write_bytes(contents)
    sidecar = root / "reviews" / f"{name}.review.json"
    sidecar.write_text(json.dumps({
        "circuit_id": name,
        "base_circuit": "c499",
        "circuit_sha256": sha256(contents).hexdigest(),
        "source": "Test circuit reviewed by hand",
        "flagged_gates": ["z"],
        **changes,
    }), encoding="utf-8")
    return sidecar


def test_default_corpus_has_disjoint_grouped_folds():
    report = build_dataset()
    cases = report["cases"]
    assert cases.keys() == catalog()["circuits"].keys()
    assert report["summary"]["reviewed_circuits"] == 0
    assert all(case["classification"] == "clean_benchmark" for case in cases.values())
    test_cases = []
    for fold in report["folds"]:
        train, test = set(fold["train"]), set(fold["test"])
        assert not train & test
        assert train | test == cases.keys()
        assert {cases[name]["equivalence_group"] for name in test} == {fold["held_out_group"]}
        assert all(cases[name]["equivalence_group"] != fold["held_out_group"] for name in train)
        test_cases.extend(test)
        assert ("c499" in test) == ("c1355" in test)
    assert sorted(test_cases) == sorted(cases)


@pytest.mark.parametrize("pin_checksum", [False, True])
def test_dataset_rejects_unpinned_or_changed_benchmark_bytes(tmp_path, pin_checksum):
    reference = catalog()
    entry = reference["circuits"]["c17"]
    if not pin_checksum:
        entry.pop("sha256")
    reference["circuits"] = {"c17": entry}
    (tmp_path / "catalog.json").write_text(json.dumps(reference), encoding="utf-8")
    original = (DATA_DIR / "c17.bench").read_bytes()
    (tmp_path / "c17.bench").write_bytes(original.replace(b"# c17", b"# c17 comment"))
    with pytest.raises(ValueError, match="SHA-256"):
        build_dataset(tmp_path)


def test_cli_indexes_existing_review_without_copying_labels(tmp_path):
    sidecar = _review(tmp_path)
    original_review = sidecar.read_bytes()
    circuit = tmp_path / "circuits" / "case-a.bench"
    original_circuit = circuit.read_bytes()
    output = tmp_path / "dataset.json"
    args = ["dataset", "--review-dir", str(tmp_path), "--output", str(output)]
    assert main(args) == 0
    first_run = output.read_bytes()
    report = json.loads(first_run)
    case = report["cases"]["case-a"]
    assert report["summary"]["reviewed_circuits"] == 1
    assert case["review_scope"] == "flagged_gates_only"
    assert case["review_path"] == sidecar.as_posix()
    assert case["sha256"] == sha256(original_circuit).hexdigest()
    assert case["review_sha256"] == sha256(original_review).hexdigest()
    assert "flagged_gates" not in case
    group = next(fold for fold in report["folds"] if fold["held_out_group"] == "c499-c1355")
    assert set(group["test"]) == {"case-a", "c499", "c1355"}
    assert main(args) == 0
    assert output.read_bytes() == first_run
    assert circuit.read_bytes() == original_circuit
    assert sidecar.read_bytes() == original_review


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"circuit_id": "other"}, "must match the paired filename"),
        ({"base_circuit": "missing"}, "unknown base circuit"),
        ({"flagged_gates": ["a"]}, "must be gate outputs"),
        ({"flagged_gates": ["z", "z"]}, "must be unique"),
        ({"circuit_sha256": "0" * 64}, "SHA-256 does not match"),
        ({"source": " "}, "provide the source"),
        ({"schema_version": 2}, "schema_version"),
    ],
)
def test_dataset_rejects_inconsistent_reviews(tmp_path, changes, error):
    _review(tmp_path, **changes)
    with pytest.raises(ValueError, match=error):
        build_dataset(review_dir=tmp_path)


def test_dataset_rejects_review_duplicates_and_missing_pairs(tmp_path):
    _review(tmp_path, "first")
    second_review = _review(tmp_path, "second")
    with pytest.raises(ValueError, match="duplicate of first"):
        build_dataset(review_dir=tmp_path)
    second_review.unlink()
    with pytest.raises(ValueError, match="missing for second"):
        build_dataset(review_dir=tmp_path)


def test_cli_keeps_previous_result_if_dataset_is_invalid(tmp_path):
    output = tmp_path / "dataset.json"
    output.write_bytes(b"previous result")
    with pytest.raises(SystemExit) as exc:
        main(["dataset", "--review-dir", str(tmp_path), "--output", str(output)])
    assert exc.value.code == 2
    assert output.read_bytes() == b"previous result"
