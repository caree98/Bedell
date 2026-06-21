"""schemas.py — Pydantic models for the GUV Decision Engine API."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

# All Literal types defined before any model that references them.
Occupancy = Literal["yes", "no", "mixed"]  # legacy
OccupancyPattern = Literal["continuous", "intermittent", "unoccupied"]
# Internal values.  The frontend maps 7 user-facing buckets to
# these; legacy values (correctional, shelter, industrial,
# laboratory, healthcare_clinical) are still accepted at the API.
UseCategory = Literal[
    "office", "school_k12", "healthcare_nonclinical", "transit",
    "restaurant", "residential_common", "other",
    "healthcare_clinical", "correctional", "shelter",
    "industrial", "laboratory",
]
PathogenKey = Literal[
    "sars_cov_2", "influenza_a", "measles", "tb_bovis",
    "staph_aureus", "aspergillus", "general_respiratory",
]
Tech = Literal["auto", "far_uvc_222", "upper_room_254", "in_duct_254"]
Reflectivity = Literal["low", "med", "high"]
Mode = Literal["aerosol", "surface"]
Units = Literal["metric", "imperial"]
VentilationMode = Literal["ach", "unit", "airflow"]


class VentilationInput(BaseModel):
    """Structured ventilation input.  See CalcRequest.ventilation."""
    mode: VentilationMode
    unit_id: Optional[str] = None
    unit_count: int = 1
    airflow_m3_per_h: Optional[float] = None
    airflow_unit: Literal["m3_per_h", "cfm"] = "m3_per_h"
    ach_oa_override: Optional[float] = None
    recirculation_ach: Optional[float] = None
    notes: Optional[str] = None


class CalcRequest(BaseModel):
    # Space: length_m and width_m are the authoritative dimensions;
    # area_m2 and volume_m3 are accepted for backward compatibility
    # and derived when missing (see _derive_space).
    length_m: Optional[float] = Field(None, gt=0)
    width_m:  Optional[float] = Field(None, gt=0)
    area_m2:  Optional[float] = Field(None, gt=0)
    height_m: float = Field(..., gt=0)
    volume_m3: Optional[float] = Field(None, gt=0)
    units: Units = "metric"
    # When a structured `ventilation` block is supplied, ach_oa
    # and ach_recirc are derived server-side.  Defaulting to 0
    # here lets the validator accept a request that only sets
    # `ventilation`; the route handler overwrites these.
    ach_oa: float = Field(0.0, ge=0)
    ach_recirc: float = Field(0.0, ge=0)
    # Optional structured ventilation input.  When provided, the
    # `before` validator uses it to derive ach_oa and ach_recirc.
    ventilation: Optional[VentilationInput] = None
    # Occupancy: number of people + pattern.
    occupants: int = Field(..., ge=0)
    occupancy_pattern: OccupancyPattern = "continuous"
    occupancy_hours_per_day: Optional[float] = Field(None, ge=0, le=24)
    exposure_hours: float = Field(..., ge=0)
    use_category: UseCategory
    pathogen: PathogenKey
    target_log: float = Field(..., gt=0)
    mode: Mode
    tech: Tech = "auto"
    reflectivity: Reflectivity = "med"
    elec_cost: float = Field(0.15, ge=0)
    op_hours: float = Field(3000, ge=0)

    @model_validator(mode="before")
    @classmethod
    def _derive_space(cls, values):
        """Compute area_m2 and volume_m3 from length/width/height.

        Runs in "before" mode so missing optional fields don't trip
        the Pydantic required-field check.  Also normalizes the
        legacy `occupied` field into the new `occupancy_pattern`.
        """
        if not isinstance(values, dict):
            return values
        length = values.get("length_m")
        width = values.get("width_m")
        if length is not None and width is not None:
            derived = length * width
            values.setdefault("area_m2", derived)
        if values.get("area_m2") is None:
            raise ValueError(
                "Provide either area_m2, or both length_m and width_m."
            )
        if values.get("volume_m3") is None:
            values["volume_m3"] = values["area_m2"] * values["height_m"]
        # Backward-compat: map legacy `occupied` to the new pattern.
        legacy = values.get("occupied")
        if legacy is not None and "occupancy_pattern" not in values:
            values["occupancy_pattern"] = {
                "yes":   "continuous",
                "no":    "unoccupied",
                "mixed": "intermittent",
            }.get(legacy, "continuous")
        if "occupancy_pattern" not in values:
            values["occupancy_pattern"] = (
                "continuous" if values.get("occupants", 0) > 0 else "unoccupied"
            )
        return values


# Resolve forward references (needed because of `from __future__ import annotations`).
CalcRequest.model_rebuild()
VentilationInput.model_rebuild()


class DecisionResponse(BaseModel):
    technology: Tech
    klass: Literal["recommend", "conditional", "avoid"] = Field(alias="class")
    reasons: list[str]
    caveats: list[str]
    model_config = {"populate_by_name": True}


class CalcResponse(BaseModel):
    decision: DecisionResponse
    analysis: dict
    input: CalcRequest


# --- Catalog ---

class ClaimOut(BaseModel):
    id: int
    metric: str
    value: float
    conditions: Optional[str] = None
    citation_id: str


class CitationRef(BaseModel):
    id: str
    type: str
    authors: Optional[str] = None
    title: str
    venue: Optional[str] = None
    year: Optional[int] = None
    url: Optional[str] = None
    notes: Optional[str] = None
    role: Optional[str] = None


class FixtureSummary(BaseModel):
    id: str
    manufacturer: str
    model: str
    category: str
    wavelength_nm: Optional[object] = None
    claimed_log_reduction_h: Optional[float] = None
    claimed_log_reduction_pass: Optional[float] = None
    source: Optional[str] = None


class FixtureDetail(BaseModel):
    id: str
    manufacturer: str
    model: str
    category: str
    wavelength_nm: Optional[object] = None
    electrical_input_W: Optional[float] = None
    uv_c_output_W: Optional[float] = None
    irradiance_at_2m_mWcm2: Optional[float] = None
    coverage_area_m2: Optional[float] = None
    avg_upper_irradiance_mWcm2: Optional[float] = None
    duct_cross_section_m2: Optional[float] = None
    t_residence_s: Optional[float] = None
    claimed_log_reduction_h: Optional[float] = None
    claimed_log_reduction_pass: Optional[float] = None
    claimed_applications: list[str] = []
    archived: bool = False
    claims: list[ClaimOut] = []
    citations: list[CitationRef] = []


class CitationOut(BaseModel):
    id: str
    type: str
    authors: Optional[str] = None
    title: str
    venue: Optional[str] = None
    year: Optional[int] = None
    url: Optional[str] = None
    notes: Optional[str] = None


class VentilationUnitOut(BaseModel):
    id: str
    manufacturer: str
    model: str
    type: str
    supply_airflow_m3_per_h: Optional[float] = None
    outdoor_air_fraction: Optional[float] = None
    efficiency_notes: Optional[str] = None
    source: Optional[str] = None


class VentilationUnitDetail(VentilationUnitOut):
    pass


class CitationDetail(CitationOut):
    referenced_by: list[dict] = []
