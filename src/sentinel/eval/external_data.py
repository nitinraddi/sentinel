"""Read passive feature tables and separate, independent gate annotations."""

import csv
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from typing import Annotated, Literal, TypeVar
from urllib.parse import urlsplit

from pydantic import Field, ValidationError, field_validator

from sentinel.schemas import Contract

_ID = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")]
_TEXT = Annotated[str, Field(min_length=1)]
_SHA256 = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Label = Literal["positive", "negative", "unknown"]


class _CaseRow(Contract):
    case_id: _ID
    base_circuit: _ID
    equivalence_group: _ID
    gate_count: int = Field(gt=0)
    source_url: _TEXT
    version: _TEXT
    source_sha256: _SHA256
    usage_terms: _TEXT

    @field_validator("source_url")
    @classmethod
    def _source_has_host(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("provide an HTTP or HTTPS source URL without credentials")
        return value


class GateMeasurements(Contract):
    """Features used by SENTINEL scores, with no gate logic or wiring."""

    case_id: _ID
    gate_id: _ID
    minority_probability: float = Field(ge=0, le=.5, allow_inf_nan=False)
    rarity_gain_bits: float = Field(ge=0, allow_inf_nan=False)
    distance_to_output: int | None = Field(ge=0)

    @field_validator("distance_to_output", mode="before")
    @classmethod
    def _blank_is_unreachable(cls, value: str | int | None) -> str | int | None:
        return None if value == "" else value


class _LabelRow(Contract):
    case_id: _ID
    gate_id: _ID
    label: Label
    gates_sha256: _SHA256


@dataclass(frozen=True)
class ExternalData:
    cases: dict[str, dict]
    gates: dict[str, dict[str, GateMeasurements]]
    labels: dict[str, dict[str, Label]]
    input_sha256: dict[str, str]


_Row = TypeVar("_Row", bound=Contract)


def _read_table(path: Path, model: type[_Row]) -> tuple[list[_Row], str]:
    raw = path.read_bytes()
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    expected = set(model.model_fields)
    rows = []
    try:
        header = reader.fieldnames or []
        if len(header) != len(expected) or set(header) != expected:
            raise ValueError(f"{path} requires exactly these column names: {', '.join(model.model_fields)}")
        for cells in reader:
            if None in cells or None in cells.values():
                raise ValueError(f"{path}:{reader.line_num} has the wrong number of CSV fields")
            rows.append(model.model_validate({name: value.strip() for name, value in cells.items()}))
    except (csv.Error, ValidationError) as exc:
        raise ValueError(f"{path}:{reader.line_num} {exc}") from exc
    return rows, sha256(raw).hexdigest()


def load_external_data(root: Path, existing_cases: dict) -> ExternalData:
    """Validate table integrity and preserve the clean catalog's group assignments."""
    case_rows, cases_hash = _read_table(root / "cases.csv", _CaseRow)
    gate_rows, gates_hash = _read_table(root / "gates.csv", GateMeasurements)
    label_rows, labels_hash = _read_table(root / "labels.csv", _LabelRow)
    if not case_rows:
        raise ValueError(f"{root / 'cases.csv'} contains no cases")

    known_groups = {case["base_circuit"].casefold(): case["equivalence_group"] for case in existing_cases.values()}
    case_ids = {case_id.casefold() for case_id in existing_cases}
    cases = {}
    for row in case_rows:
        if row.case_id.casefold() in case_ids:
            raise ValueError(f"duplicate case ID {row.case_id!r}")
        case_ids.add(row.case_id.casefold())
        group = known_groups.setdefault(row.base_circuit.casefold(), row.equivalence_group)
        if row.equivalence_group != group:
            raise ValueError(f"{row.case_id} must use equivalence group {group!r} for {row.base_circuit!r}")
        cases[row.case_id] = {**row.model_dump(exclude={"case_id"}), "classification": "external_features"}

    gates: dict[str, dict[str, GateMeasurements]] = defaultdict(dict)
    for row in gate_rows:
        if row.case_id not in cases:
            raise ValueError(f"gate {row.gate_id!r} references unknown case {row.case_id!r}")
        if row.gate_id in gates[row.case_id]:
            raise ValueError(f"{row.case_id} contains duplicate gate {row.gate_id!r}")
        if row.distance_to_output is not None and row.distance_to_output >= cases[row.case_id]["gate_count"]:
            raise ValueError(f"{row.case_id} gate {row.gate_id!r} has an output distance outside its gate count")
        gates[row.case_id][row.gate_id] = row

    labels: dict[str, dict[str, Label]] = defaultdict(dict)
    for row in label_rows:
        if row.gates_sha256 != gates_hash:
            raise ValueError(f"{row.case_id} annotation checksum does not match gates.csv")
        if row.gate_id not in gates.get(row.case_id, {}):
            raise ValueError(f"annotation references unknown gate {row.gate_id!r} in case {row.case_id!r}")
        if row.gate_id in labels[row.case_id]:
            raise ValueError(f"{row.case_id} contains duplicate annotations for gate {row.gate_id!r}")
        labels[row.case_id][row.gate_id] = row.label

    fingerprints: dict[str, str] = {}
    for case_id, case in cases.items():
        if len(gates[case_id]) != case["gate_count"]:
            raise ValueError(f"{case_id} has {len(gates[case_id])} measured gates, expected {case['gate_count']}")
        measurements = [row.model_dump(exclude={"case_id"}) for _, row in sorted(gates[case_id].items())]
        digest = sha256(json.dumps(measurements, sort_keys=True).encode()).hexdigest()
        if digest in fingerprints:
            raise ValueError(f"{case_id} duplicates the measurements in {fingerprints[digest]}")
        fingerprints[digest] = case_id
        case["feature_sha256"] = digest
        labels.setdefault(case_id, {})

    return ExternalData(cases, dict(gates), dict(labels), {
        "cases.csv": cases_hash, "gates.csv": gates_hash, "labels.csv": labels_hash,
    })
