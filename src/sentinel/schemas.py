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

