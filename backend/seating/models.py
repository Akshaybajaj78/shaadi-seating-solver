"""Domain models for the seating solver."""
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Guest:
    """One person invited to the wedding."""

    id: str
    name: str
    family: str
    age: int = 30
    wheelchair: bool = False
    needs_warm: bool = False
    rsvp: bool = True


@dataclass(frozen=True)
class Table:
    """One round table with its microclimate."""

    id: str
    name: str
    capacity: int = 10
    warmth: int = 3  # 1 (cold corner) .. 5 (next to the heater)
    draught: int = 2  # 1 (snug) .. 5 (right in the doorway)
    wheelchair_slots: int = 0
    near_stage: bool = False


@dataclass(frozen=True)
class Rule:
    """A relationship between two guests."""

    kind: Literal["apart", "together"]
    a: str
    b: str
    weight: int = 50
