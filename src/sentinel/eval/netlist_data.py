"""Read original gate-level netlists and separate source annotations."""

import csv
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from sentinel.netlist import NetlistGraph, load_bench, parse_structural_verilog

CASE_COLUMNS = (
    "case_id", "base_circuit", "equivalence_group", "source_url", "version", "usage_terms",
    "published_description", "trigger_type", "payload_type",
)
LABEL_COLUMNS = ("case_id", "gate_id", "label")


def _read_csv(path: Path, columns: tuple[str, ...], *, optional: tuple[str, ...] = ()) -> list[dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            actual = tuple(reader.fieldnames or ())
            allowed = set(columns) | set(optional)
            if not set(columns).issubset(actual) or len(actual) != len(set(actual)) or set(actual) - allowed:
                raise ValueError(f"{path} needs columns: {', '.join(columns)}")
            rows = []
            for number, row in enumerate(reader, start=2):
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"{path}:{number} has the wrong number of CSV fields")
                rows.append({key: value.strip() for key, value in row.items()})
            return rows
    except (OSError, csv.Error, UnicodeError) as exc:
        raise ValueError(f"could not read {path}: {exc}") from exc


def _safe_id(value: str, field: str) -> str:
    import re

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value):
        raise ValueError(f"{field} must be a simple stable identifier: {value!r}")
    return value


def _parse(path: Path, case_id: str):
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".bench":
        return load_bench(path)
    if path.suffix.lower() == ".v":
        return parse_structural_verilog(text, name=case_id)
    raise ValueError(f"{path}: only .bench and structural .v files are supported")


def load_netlist_dataset(root: Path, clean: dict, existing_cases: dict) -> tuple[dict, dict, dict]:
    """Compute circuit validity and provenance; use labels only as evaluation metadata."""
    metadata_rows = _read_csv(root / "cases.csv", CASE_COLUMNS)
    label_rows = _read_csv(root / "labels.csv", ("case_id", "gate_id"), optional=("label",))
    if not metadata_rows:
        raise ValueError(f"{root / 'cases.csv'} contains no cases")

    by_case: dict[str, dict] = {}
    base_groups: dict[str, str] = {}
    clean_by_name = {name.casefold(): row for name, row in clean.items()}
    existing_case_ids = {case_id.casefold() for case_id in existing_cases}
    existing_base_groups = {
        case["base_circuit"].casefold(): case["equivalence_group"] for case in existing_cases.values()
    }
    known_hashes = {
        digest for row in existing_cases.values()
        if (digest := row.get("sha256") or row.get("source_sha256")) is not None
    }
    circuits = {}
    for row in metadata_rows:
        case_id = _safe_id(row["case_id"], "case_id")
        base = _safe_id(row["base_circuit"], "base_circuit")
        group = _safe_id(row["equivalence_group"], "equivalence_group")
        if case_id.casefold() in existing_case_ids or case_id.casefold() in {known.casefold() for known in by_case}:
            raise ValueError(f"duplicate case ID {case_id!r}")
        if any(not row[key] for key in ("source_url", "version", "usage_terms", "published_description")):
            raise ValueError(f"{case_id}: source, version, usage terms, and published description are required")
        parsed_url = urlsplit(row["source_url"])
        if parsed_url.scheme not in ("http", "https") or not parsed_url.hostname:
            raise ValueError(f"{case_id}: source_url must be an HTTP or HTTPS URL")
        previous_group = base_groups.setdefault(base.casefold(), existing_base_groups.get(base.casefold(), group))
        if previous_group != group:
            raise ValueError(f"{case_id}: all variants of base {base!r} must share equivalence group {previous_group!r}")
        known = clean_by_name.get(base.casefold())
        if known is not None and known["equivalence_group"] != group:
            raise ValueError(f"{case_id}: base {base!r} must use catalog group {known['equivalence_group']!r}")

        matches = [path for suffix in (".bench", ".v") if (path := root / "netlists" / f"{case_id}{suffix}").is_file()]
        if len(matches) != 1:
            raise ValueError(f"{root / 'netlists'}: expected exactly one {case_id}.bench or {case_id}.v")
        path = matches[0]
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        if digest in known_hashes:
            raise ValueError(f"{path}: exact duplicate of another benchmark or evaluation case")
        circuit = _parse(path, case_id)
        NetlistGraph(circuit)
        known_hashes.add(digest)
        circuits[case_id] = circuit
        by_case[case_id] = {
            "classification": "external_netlist",
            "base_circuit": base,
            "equivalence_group": group,
            "circuit_path": path.as_posix(),
            "source_sha256": digest,
            "source_url": row["source_url"],
            "version": row["version"],
            "usage_terms": row["usage_terms"],
            "published_description": row["published_description"],
            "trigger_type": row["trigger_type"],
            "payload_type": row["payload_type"],
            "gate_count": len(circuit.gates),
            "primary_inputs": len(circuit.inputs),
            "primary_outputs": len(circuit.outputs),
            "netlist_format": path.suffix.lower().lstrip("."),
            "conversion": "structural Verilog parsed to the internal BENCH-equivalent Circuit model" if path.suffix.lower() == ".v" else None,
            "sha256": digest,
        }

    declared = set(by_case)
    supplied = {path.stem for extension in ("*.bench", "*.v") for path in (root / "netlists").glob(extension)}
    if declared != supplied:
        missing = sorted(declared - supplied)
        unlisted = sorted(supplied - declared)
        detail = []
        if missing:
            detail.append(f"missing netlists for {', '.join(missing)}")
        if unlisted:
            detail.append(f"netlists absent from cases.csv: {', '.join(unlisted)}")
        raise ValueError(f"{root / 'netlists'}: " + "; ".join(detail))

    labels: dict[str, dict[str, str]] = defaultdict(dict)
    case_ids = {case_id.casefold(): case_id for case_id in by_case}
    for row in label_rows:
        case_id = case_ids.get(row["case_id"].casefold())
        if case_id is None:
            raise ValueError(f"labels.csv references unknown case {row['case_id']!r}")
        gate_id = row["gate_id"]
        if gate_id not in {gate.out for gate in circuits[case_id].gates}:
            raise ValueError(f"labels.csv gate {gate_id!r} is not a gate output in {case_id}")
        raw_label = row.get("label")
        label = ("positive" if raw_label is None else raw_label.lower() or "unknown")
        if label not in ("positive", "unknown"):
            raise ValueError("labels.csv accepts only published positive gates and unknown annotations")
        if gate_id in labels[case_id]:
            raise ValueError(f"labels.csv contains duplicate gate {gate_id!r} in {case_id}")
        labels[case_id][gate_id] = label
    for case_id, circuit in circuits.items():
        if not any(value == "positive" for value in labels.get(case_id, {}).values()):
            raise ValueError(f"{case_id}: labels.csv needs at least one source-confirmed Trojan gate")
        labels.setdefault(case_id, {})
        by_case[case_id]["labels_scope"] = "source-confirmed Trojan gates only; unlisted gates are unknown"

    labels_path = root / "labels.csv"
    hashes = {"labels.csv": sha256(labels_path.read_bytes()).hexdigest()}
    return by_case, dict(labels), hashes
