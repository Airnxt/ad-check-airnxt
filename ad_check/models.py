"""Pydantic v2 data models for AD Check."""

from enum import Enum

from pydantic import BaseModel, ValidationInfo, field_validator


class MSNRange(BaseModel):
    """An inclusive MSN range [min, max]."""

    min: int
    max: int

    @field_validator("max")
    @classmethod
    def max_gte_min(cls, v: int, info: ValidationInfo) -> int:
        if "min" in info.data and v < info.data["min"]:
            raise ValueError("max must be >= min")
        return v


class ADExtraction(BaseModel):
    """Structured data extracted from an EASA Airworthiness Directive."""

    ad_number: str | None = None
    title: str | None = None
    type_certificate_holder: str | None = None
    aircraft_types: list[str] = []
    type_designations: list[str] = []
    msn_ranges: list[MSNRange] = []
    msn_list: list[int] = []
    effectivity_conditions: list[str] = []
    required_action: str | None = None
    compliance_deadline: str | None = None
    supersedes: list[str] = []
    notes: str | None = None


class Verdict(str, Enum):
    """Applicability verdict for a single MSN."""

    APPLICABLE = "APPLICABLE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    INCONCLUSIVE = "INCONCLUSIVE"


class MSNResult(BaseModel):
    """Applicability result for a single MSN."""

    msn: int
    verdict: Verdict
    confidence: float
    reasoning: str


class FleetInput(BaseModel):
    """User-supplied fleet query: aircraft type + list of MSNs to check."""

    aircraft_type: str
    msns: list[int]

    @field_validator("msns")
    @classmethod
    def msns_not_empty(cls, v: list[int]) -> list[int]:
        if not v:
            raise ValueError("At least one MSN is required")
        return v


class ADCheckResult(BaseModel):
    """Final output: the extracted AD data plus per-MSN results."""

    ad: ADExtraction
    results: list[MSNResult]
    cache_hit: bool = False
