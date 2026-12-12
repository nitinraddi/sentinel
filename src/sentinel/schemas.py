"""Versioned data contracts shared by the netlist and its consumers."""

from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class GateType(str, Enum):
    AND = "AND"
    NAND = "NAND"
    OR = "OR"
    NOR = "NOR"
    XOR = "XOR"
    XNOR = "XNOR"
    NOT = "NOT"
    BUFF = "BUFF"


class Contract(BaseModel):
    """Validate contracts at the boundary and keep parsed circuits immutable."""

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


class Gate(Contract):
    out: str
    type: GateType
    inputs: tuple[str, ...] = Field(alias="in", min_length=1)


class Circuit(Contract):
    schema_version: Literal[1] = 1
    name: str
    inputs: tuple[str, ...] = Field(min_length=1)
    outputs: tuple[str, ...] = Field(min_length=1)
    gates: tuple[Gate, ...]


class Probability(Contract):
    """Describe P(1), including samples with a missing signal state."""

    value: float | None = Field(ge=0, le=1)
    method: Literal["exact", "propagated", "sampled"]
    n_samples: int | None = Field(default=None, gt=0)
    zero_hits: bool = False
    unobserved_value: Literal[0, 1] | None = None

    def display(self) -> str:
        """Format P(1), using an approximate resolution for an unseen state."""
        if self.value is not None:
            return f"{self.value:.8g}"
        if self.unobserved_value == 0:
            return f"above about 1 - 1/{self.n_samples}"
        return f"below about 1/{self.n_samples}"


class ReviewAnnotation(Contract):
    """Record human review of an existing netlist for evaluation use."""

    schema_version: Literal[1] = 1
    circuit_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    base_circuit: str = Field(min_length=1)
    circuit_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source: str = Field(min_length=1)
    flagged_gates: tuple[str, ...] = Field(min_length=1)

    @field_validator("source")
    @classmethod
    def require_provenance(cls, source: str) -> str:
        if not source.strip():
            raise ValueError("provide the source of the human review")
        return source.strip()

    @field_validator("flagged_gates")
    @classmethod
    def require_unique_flags(cls, names: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(names)) != len(names):
            raise ValueError("flagged gates must be unique")
        return names


RankingMethod = Literal["rules", "rarity", "random"]


class RuleWeights(Contract):
    rarity: float = Field(ge=0, le=1)
    rarity_gain: float = Field(ge=0, le=1)
    output_proximity: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def validate_weights(self) -> "RuleWeights":
        if abs(self.rarity + self.rarity_gain + self.output_proximity - 1) > 1e-9:
            raise ValueError("rule weights must add up to 1")
        return self


class DetectorConfig(Contract):
    max_exact_inputs: int = Field(gt=0)
    sample_count: int = Field(gt=0)
    seed: int = Field(ge=0)
    top_k: int = Field(gt=0)
    rarity_bits_ceiling: float = Field(gt=0, allow_inf_nan=False)
    gain_bits_ceiling: float = Field(gt=0, allow_inf_nan=False)
    weights: RuleWeights


class GateFeatures(Contract):
    gate_type: GateType
    probability: Probability
    sampled_probability: Probability
    sample_difference: float | None
    minority_probability: float
    minority_log10: float | None
    rarity_gain_bits: float
    fan_in: int
    fan_out: int
    level: int
    distance_to_output: int | None
    cone_primary_inputs: int
    cone_size: int
    shared_cone_fraction: float
    neighbor_gate_counts: dict[GateType, int]
    reachable_outputs: int
    output_paths: int
    output_paths_capped: bool
    all_paths_via_parity: bool
    all_paths_via_and_or: bool


class FlaggedGate(Contract):
    net: str
    score: float = Field(ge=0, le=1)
    reasons: tuple[str, ...]
    features: GateFeatures
    contributions: dict[str, float]


class RegionEdge(Contract):
    source: str
    target: str


class SuspiciousRegion(Contract):
    nets: tuple[str, ...]
    edges: tuple[RegionEdge, ...]


class DetectionModelInfo(Contract):
    method: RankingMethod
    config: DetectorConfig
    fitted: Literal[False] = False


class DetectionResult(Contract):
    schema_version: Literal[1] = 1
    circuit_id: str
    gates_examined: int
    flagged: tuple[FlaggedGate, ...]
    regions: tuple[SuspiciousRegion, ...]
    model_info: DetectionModelInfo
    review: dict[str, dict]
    timing: dict
    power: dict
    probability_methods: dict[str, int]


LogicBit = Annotated[int, Field(strict=True, ge=0, le=1)]


class VectorCase(Contract):
    case_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
    inputs: dict[str, LogicBit]
    expected_outputs: dict[str, LogicBit] | None = Field(default=None, min_length=1)


class VectorSuite(Contract):
    schema_version: Literal[1] = 1
    circuit_id: str = Field(min_length=1)
    cases: tuple[VectorCase, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def require_unique_case_ids(self) -> "VectorSuite":
        if len({case.case_id for case in self.cases}) != len(self.cases):
            raise ValueError("verification case IDs must be unique")
        return self


VerificationStatus = Literal["passed", "output_mismatch", "observed", "simulator_disagreement"]


class VectorEvidence(VectorCase):
    status: VerificationStatus
    scalar_outputs: dict[str, LogicBit]
    packed_outputs: dict[str, LogicBit]
    mismatched_outputs: tuple[str, ...]
    simulator_disagreements: tuple[str, ...]


class VerificationSummary(Contract):
    passed: int = Field(ge=0)
    output_mismatch: int = Field(ge=0)
    observed: int = Field(ge=0)
    simulator_disagreement: int = Field(ge=0)


class VerificationEvidence(Contract):
    schema_version: Literal[1] = 1
    circuit_id: str
    mode: Literal["explicit_vectors"] = "explicit_vectors"
    summary: VerificationSummary
    cases: tuple[VectorEvidence, ...]

