"""test_engine.py — mirrors the Node smoke test against the Python engine."""

from __future__ import annotations

import math

import pytest

from app.engine import constants as C
from app.engine.engine import (
    analyze_far_uvc, analyze_upper_room, analyze_in_duct,
    decide, dose_for_log_reduction,
)


DEFAULT_INPUT = {
    "volume_m3": 100, "area_m2": 40, "height_m": 2.7,
    "ach_oa": 2, "ach_recirc": 3,
    "occupied": "yes", "occupants": 10, "exposure_hours": 8,
    "use_category": "office",
    "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
    "tech": "far_uvc_222", "reflectivity": "med",
    "elec_cost": 0.15, "op_hours": 3000,
}


def test_dose_1log_sars_222():
    d = dose_for_log_reduction(C.PATHOGENS["sars_cov_2"]["k_222"], 1)
    assert math.isclose(d, 12.79, abs_tol=0.05), f"got {d:.3f}"


def test_dose_1log_sars_254():
    d = dose_for_log_reduction(C.PATHOGENS["sars_cov_2"]["k_254"], 1)
    assert math.isclose(d, 44.29, abs_tol=0.1), f"got {d:.3f}"


def test_far_uvc_runs():
    a = analyze_far_uvc(DEFAULT_INPUT)
    assert a["fixtures"] >= 1
    assert a["tlv_margin"] > 0
    assert a["energy_kWh"] > 0


def test_upper_room_runs():
    inp = {**DEFAULT_INPUT, "tech": "auto", "occupied": "mixed", "reflectivity": "med"}
    a = analyze_upper_room(inp)
    assert a["ach_uv_per_fixture"] > 0
    assert a["log_per_hour_uv_only"] > 0
    assert a["fixtures"] >= 1


def test_in_duct_runs():
    inp = {**DEFAULT_INPUT, "tech": "auto", "occupied": "no", "ach_recirc": 4}
    a = analyze_in_duct(inp)
    assert 0.0 <= a["frac_per_pass"] <= 1.0
    assert a["log_per_pass"] >= 0.0


def test_decide_occupied_picks_far_uvc():
    inp = {**DEFAULT_INPUT, "tech": "auto", "occupied": "yes"}
    d = decide(inp)
    assert d["technology"] == "far_uvc_222"


def test_decide_unoccupied_picks_in_duct():
    inp = {**DEFAULT_INPUT, "tech": "auto", "occupied": "no"}
    d = decide(inp)
    assert d["technology"] == "in_duct_254"


def test_decide_mixed_picks_upper_room():
    inp = {**DEFAULT_INPUT, "tech": "auto", "occupied": "mixed"}
    d = decide(inp)
    assert d["technology"] == "upper_room_254"


def test_decide_explicit_choice():
    inp = {**DEFAULT_INPUT, "tech": "upper_room_254", "occupied": "no"}
    d = decide(inp)
    assert d["technology"] == "upper_room_254"


def test_low_ceiling_triggers_warning():
    inp = {**DEFAULT_INPUT, "height_m": 2.0}
    d = decide(inp)
    assert any("Ceiling height" in r for r in d["reasons"])


def test_high_occupant_density_triggers_warning():
    inp = {**DEFAULT_INPUT, "occupants": 50, "area_m2": 40}  # 125 per 100 m^2
    d = decide(inp)
    assert any("Occupant density" in r for r in d["reasons"])


def test_normal_inputs_have_no_density_or_height_warning():
    # Default input has 10 people in 40 m^2 = 25 per 100 m^2, which is
    # above the 5/100 m^2 density flag.  A spacious lobby (4 per 100 m^2)
    # and a 3 m ceiling should trigger neither warning.
    inp = {**DEFAULT_INPUT, "height_m": 3.0, "occupants": 2, "area_m2": 50}
    d = decide(inp)
    assert not any("Ceiling height" in r for r in d["reasons"])
    assert not any("Occupant density" in r for r in d["reasons"])
