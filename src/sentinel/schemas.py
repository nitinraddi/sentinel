"""Versioned data contracts shared by the netlist and its consumers."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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

