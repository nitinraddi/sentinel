"""Index clean benchmarks and existing reviewed cases for offline evaluation."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from sentinel.benchmarks import DATA_DIR, audit_benchmarks
from sentinel.netlist import parse_bench
from sentinel.runs import run_metadata
from sentinel.schemas import ReviewAnnotation

from .external_data import ExternalData, load_external_data
from .netlist_data import load_netlist_dataset


def _reviewed_cases(root: Path, clean: dict) -> dict:
    """Bind each sidecar to one netlist and verify its referenced gate outputs."""
    sidecars = {path.name.removesuffix(".review.json"): path for path in (root / "reviews").glob("*.review.json")}
    circuits = {path.stem: path for path in (root / "circuits").glob("*.bench")}
    if not sidecars and not circuits:
        raise ValueError(f"{root}: expected paired circuits/*.bench and reviews/*.review.json files")
    if sidecars.keys() != circuits.keys():
        unpaired = ", ".join(sorted(sidecars.keys() ^ circuits.keys()))
        raise ValueError(f"{root}: circuit or review file missing for {unpaired}")

    known_hashes = {record["sha256"]: name for name, record in clean.items()}
    cases = {}
    for name in sorted(circuits):
        if name in clean:
            raise ValueError(f"{name}: reviewed circuit ID overlaps a benchmark name")
        sidecar = sidecars[name]
        annotation_bytes = sidecar.read_bytes()
        annotation = ReviewAnnotation.model_validate_json(annotation_bytes)
        if annotation.circuit_id != name:
            raise ValueError(f"{sidecar}: circuit_id must match the paired filename")
        if annotation.base_circuit not in clean:
            raise ValueError(f"{sidecar}: unknown base circuit {annotation.base_circuit!r}")

        path = circuits[name]
        contents = path.read_bytes()
        digest = sha256(contents).hexdigest()
        if digest != annotation.circuit_sha256:
            raise ValueError(f"{path}: SHA-256 does not match the review annotation")
        if digest in known_hashes:
            raise ValueError(f"{path}: exact duplicate of {known_hashes[digest]}")
        known_hashes[digest] = name
        circuit = parse_bench(contents.decode("utf-8-sig"), name=name)
        unknown = set(annotation.flagged_gates) - {gate.out for gate in circuit.gates}
        if unknown:
            raise ValueError(f"{sidecar}: flagged IDs must be gate outputs: {', '.join(sorted(unknown))}")

        cases[name] = {
            "classification": "reviewed",
            "base_circuit": annotation.base_circuit,
            "equivalence_group": clean[annotation.base_circuit]["equivalence_group"],
            "circuit_path": path.as_posix(),
            "sha256": digest,
            "review_path": sidecar.as_posix(),
            "review_sha256": sha256(annotation_bytes).hexdigest(),
            "review_scope": "flagged_gates_only",
            "source": annotation.source,
            "gate_count": len(circuit.gates),
        }
    return cases


def _folds(cases: dict) -> list[dict]:
    """Hold out each equivalence group together with its reviewed derivatives."""
    groups = defaultdict(list)
    for name, case in sorted(cases.items()):
        groups[case["equivalence_group"]].append(name)
    if len(groups) < 2:
        raise ValueError("grouped evaluation needs at least two equivalence groups")
    return [
        {
            "held_out_group": group,
            "test": names,
            "train": sorted(cases.keys() - set(names)),
        }
        for group, names in sorted(groups.items())
    ]


def load_dataset(
    data_dir: Path = DATA_DIR, review_dir: Path | None = None, external_dir: Path | None = None,
    netlist_dir: Path | None = None,
) -> tuple[dict, ExternalData | None, dict[str, dict[str, str]]]:
    """Return grouped provenance, optional feature tables, and netlist labels."""
    clean = audit_benchmarks(data_dir, require_checksums=True)["circuits"]
    cases = {
        name: {
            "classification": "clean_benchmark",
            "base_circuit": name,
            "equivalence_group": record["equivalence_group"],
            "circuit_path": (data_dir / f"{name}.bench").as_posix(),
            "sha256": record["sha256"],
            "source": record["source_url"],
            "gate_count": record["gates"],
        }
        for name, record in sorted(clean.items())
    }
    reviewed = _reviewed_cases(review_dir, clean) if review_dir is not None else {}
    cases.update(reviewed)
    external = load_external_data(external_dir, cases) if external_dir is not None else None
    if external is not None:
        cases.update(external.cases)
    netlist_labels = {}
    annotation_hashes = {}
    if netlist_dir is not None:
        netlist_cases, netlist_labels, annotation_hashes = load_netlist_dataset(netlist_dir, clean, cases)
        cases.update(netlist_cases)
    folds = _folds(cases)
    config = {
        "benchmark_dir": data_dir.as_posix(),
        "review_dir": review_dir.as_posix() if review_dir is not None else None,
        "external_feature_dir": external_dir.as_posix() if external_dir is not None else None,
        "netlist_dir": netlist_dir.as_posix() if netlist_dir is not None else None,
        "split": "leave_one_equivalence_group_out",
    }
    manifest = {
        **run_metadata(seed=None, config=config),
        "summary": {
            "clean_benchmarks": len(clean),
            "reviewed_circuits": len(reviewed),
            "external_netlists": sum(case["classification"] == "external_netlist" for case in cases.values()),
            "groups": len(folds),
        },
        "cases": cases,
        "folds": folds,
    }
    if external is not None:
        manifest["summary"]["external_feature_circuits"] = len(external.cases)
        manifest["external_input_sha256"] = external.input_sha256
    if annotation_hashes:
        manifest["annotation_input_sha256"] = annotation_hashes
    return manifest, external, netlist_labels


def build_dataset(
    data_dir: Path = DATA_DIR, review_dir: Path | None = None, external_dir: Path | None = None,
    netlist_dir: Path | None = None,
) -> dict:
    """Return a deterministic manifest of validated inputs and grouped folds."""
    manifest, _, _ = load_dataset(data_dir, review_dir, external_dir, netlist_dir)
    return manifest
