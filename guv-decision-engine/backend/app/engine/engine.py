"""engine.py
-----------------------------------------------------------------
GUV Deployment Decision Engine — calculation engine.

Pure functions. No I/O, no FastAPI imports.  Reads constants from
./constants.py.

This is a 1:1 port of the JavaScript engine.  The Node smoke test
and the React frontend (now calling the FastAPI server) both
exercise the same logic via this file.
-----------------------------------------------------------------
"""

from __future__ import annotations

import math
from typing import Any

from . import constants as C


# --- Helpers ---

def dose_for_log_reduction(k: float, log: float) -> float:
    """Dose in J/m^2 required for `log` log-reduction.

    S = 10^(-log) = exp(-k D)  =>  D = ln(10) * log / k
    """
    return (C.UNIT["ln10"] * log) / k


def jm2_to_mjcm2(x: float) -> float:
    return x / C.UNIT["mJcm2_to_Jm2"]


def mjcm2_to_jm2(x: float) -> float:
    return x * C.UNIT["mJcm2_to_Jm2"]


def round_sig(x: float, n: int) -> float:
    if not math.isfinite(x):
        return float("nan")
    p = 10 ** n
    return round(x * p) / p


# --- Per-technology analyses ---

def analyze_far_uvc(inp: dict[str, Any]) -> dict[str, Any]:
    p = C.PATHOGENS[inp["pathogen"]]
    k = p["k_222"]
    i_mwcm2 = C.FIXTURES["far_uvc_222"]["irradiance_at_2m_mWcm2"]
    i_wm2 = i_mwcm2 * 10.0
    k_uv_per_s = k * i_wm2
    ach_uv_per_fixture = k_uv_per_s * 3600.0 / C.UNIT["ln10"]
    ach_uv_required = inp["target_log"]
    coverage_per_fixture_m2 = 12.0
    fixtures = max(1, math.ceil(inp["area_m2"] / coverage_per_fixture_m2))
    ach_uv_delivered = ach_uv_per_fixture * (
        fixtures * coverage_per_fixture_m2 / inp["area_m2"]
    )
    log_per_hour_uv_only = ach_uv_delivered
    eye_dose_8h_mjcm2 = i_mwcm2 * inp["exposure_hours"] * 3600.0 / 1000.0
    tlv_margin = C.TLV["far_uvc_222_8h_mJcm2"] / eye_dose_8h_mjcm2
    dose_required_jm2 = dose_for_log_reduction(k, inp["target_log"])
    energy_kwh = fixtures * C.FIXTURES["far_uvc_222"]["radiant_power_W"] * inp["op_hours"] / 1000.0
    return {
        "k": k,
        "irradiance_mWcm2": i_mwcm2,
        "k_uv_per_s": k_uv_per_s,
        "ach_uv_per_fixture": ach_uv_per_fixture,
        "ach_uv_required": ach_uv_required,
        "ach_uv_delivered": ach_uv_delivered,
        "log_per_hour_uv_only": log_per_hour_uv_only,
        "fixtures": fixtures,
        "coverage_per_fixture_m2": coverage_per_fixture_m2,
        "eye_dose_8h_mJcm2": eye_dose_8h_mjcm2,
        "eye_TLV_8h_mJcm2": C.TLV["far_uvc_222_8h_mJcm2"],
        "tlv_margin": tlv_margin,
        "dose_required_Jm2": dose_required_jm2,
        "dose_required_mJcm2": jm2_to_mjcm2(dose_required_jm2),
        "energy_kWh": energy_kwh,
    }


def analyze_upper_room(inp: dict[str, Any]) -> dict[str, Any]:
    p = C.PATHOGENS[inp["pathogen"]]
    k = p["k_254"]
    refl = C.ROOM_MODEL["reflection_factor"].get(inp["reflectivity"], 1.0)
    i_upper_mwcm2 = C.FIXTURES["upper_room_254"]["avg_upper_irradiance_mWcm2"] * refl
    k_uv_per_s_raw = k * i_upper_mwcm2 * 10.0
    k_uv_per_s = k_uv_per_s_raw * C.ROOM_MODEL["upper_room_mixing_factor"]
    ach_uv_per_fixture = k_uv_per_s * 3600.0 / C.UNIT["ln10"]
    fixtures = max(1, math.ceil(inp["area_m2"] / 22.0))
    ach_uv_delivered = ach_uv_per_fixture * fixtures
    log_per_hour_uv_only = ach_uv_delivered
    energy_kwh = fixtures * C.FIXTURES["upper_room_254"]["radiant_power_W"] * inp["op_hours"] / 1000.0
    i_lower_mwcm2 = i_upper_mwcm2 / 200.0
    eye_dose_lower_8h_mjcm2 = i_lower_mwcm2 * inp["exposure_hours"] * 3600.0 / 1000.0
    return {
        "k": k,
        "upper_irradiance_mWcm2": i_upper_mwcm2,
        "reflection_factor": refl,
        "k_uv_per_s": k_uv_per_s,
        "ach_uv_per_fixture": ach_uv_per_fixture,
        "ach_uv_delivered": ach_uv_delivered,
        "log_per_hour_uv_only": log_per_hour_uv_only,
        "fixtures": fixtures,
        "energy_kWh": energy_kwh,
        "lower_irradiance_mWcm2": i_lower_mwcm2,
        "eye_dose_lower_8h_mJcm2": eye_dose_lower_8h_mjcm2,
        "eye_TLV_8h_mJcm2": C.TLV["uv_254_eye_TWA_mJcm2"],
    }


def analyze_in_duct(inp: dict[str, Any]) -> dict[str, Any]:
    p = C.PATHOGENS[inp["pathogen"]]
    k = p["k_254"]
    t_res_s = 2.0
    section_volume_m3 = 0.20
    p_per_lamp = C.FIXTURES["in_duct_254"]["radiant_power_W"]
    i_section_wm3 = (p_per_lamp * C.DUCT_MODEL["coupling_efficiency"]) / section_volume_m3
    local_i_wm2 = i_section_wm3 / 1.2
    d_pass_jm2 = local_i_wm2 * t_res_s
    log_per_pass_raw = (k * d_pass_jm2) / C.UNIT["ln10"]
    log_per_pass = min(6.0, log_per_pass_raw)
    frac_per_pass = 1.0 - 10 ** (-log_per_pass)
    passes_per_hour = max(inp["ach_recirc"], 0.0)
    ach_uv_delivered = passes_per_hour * log_per_pass
    log_per_hour_uv_only = ach_uv_delivered
    fixtures = 2
    energy_kwh = fixtures * C.FIXTURES["in_duct_254"]["radiant_power_W"] * inp["op_hours"] / 1000.0
    return {
        "k": k,
        "D_pass_Jm2": d_pass_jm2,
        "log_per_pass_raw": log_per_pass_raw,
        "log_per_pass": log_per_pass,
        "frac_per_pass": frac_per_pass,
        "passes_per_hour": passes_per_hour,
        "ach_uv_delivered": ach_uv_delivered,
        "log_per_hour_uv_only": log_per_hour_uv_only,
        "fixtures": fixtures,
        "t_res_s": t_res_s,
        "section_volume_m3": section_volume_m3,
        "energy_kWh": energy_kwh,
    }


# --- Decision logic ---

def _normalize(inp: dict[str, Any]) -> dict[str, Any]:
    """Map legacy 'occupied' to occupancy_pattern; derive
    `occupied_during_treatment` and `occupancy_fraction` from the
    pattern and (if intermittent) hours-per-day input.
    """
    out = dict(inp)
    # Derive area_m2 from length/width if not given.  The API
    # schema also does this; this keeps the engine callable from
    # raw dicts (e.g. the test suite, future tooling).
    if (out.get("area_m2") is None
            and out.get("length_m") is not None
            and out.get("width_m") is not None):
        out["area_m2"] = out["length_m"] * out["width_m"]
    if "occupancy_pattern" not in out:
        legacy = out.get("occupied")
        out["occupancy_pattern"] = {
            "yes":   "continuous",
            "no":    "unoccupied",
            "mixed": "intermittent",
        }.get(legacy, "continuous")
    pattern = out["occupancy_pattern"]
    if pattern == "unoccupied":
        out["occupied_during_treatment"] = False
        out["occupancy_fraction"] = 0.0
    elif pattern == "continuous":
        out["occupied_during_treatment"] = True
        out["occupancy_fraction"] = 1.0
    else:  # intermittent
        hrs = out.get("occupancy_hours_per_day")
        if hrs is None:
            out["occupancy_hours_per_day"] = 12.0
            hrs = 12.0
        out["occupancy_fraction"] = max(0.0, min(1.0, hrs / 24.0))
        out["occupied_during_treatment"] = True
    return out


def decide(inp: dict[str, Any]) -> dict[str, Any]:
    reasons: list[str] = []
    caveats: list[str] = []
    inp = _normalize(inp)
    pattern = inp["occupancy_pattern"]
    occupied_during = inp["occupied_during_treatment"]
    use = inp["use_category"]
    tech_pref = inp["tech"]

    if occupied_during and tech_pref == "in_duct_254":
        if inp["ach_recirc"] < 1:
            reasons.append(
                "In-duct UV requires meaningful recirculation through the AHU; current value is very low."
            )
    if use == "laboratory" and tech_pref == "far_uvc_222":
        reasons.append(
            "Far-UVC may degrade certain materials; verify compatibility with BSL-3+ materials and protocols."
        )
    if use == "healthcare_clinical" and tech_pref == "upper_room_254":
        reasons.append(
            "Upper-room GUV is an adjunct in clinical settings; do not replace source control + ventilation."
        )
    if use == "residential_common" and tech_pref == "far_uvc_222":
        reasons.append(
            "Congregate-housing spaces (dorms, group homes, nursing homes): ensure 24-hour supervised operation and consider resident comfort with visible fixtures."
        )
    if use == "restaurant":
        caveats.append(
            "Do not install GUV fixtures directly over food preparation or open food surfaces. Verify local food code and health-department requirements before deployment."
        )
    if use == "other":
        caveats.append(
            "No use-specific guidance available for this category. Verify the chosen technology with an engineer familiar with the specific space."
        )

    # Ceiling height check (NIOSH 2009): upper-room 254 nm needs >= 2.5 m
    # between the lower-room occupant breathing zone and the upper
    # zone.  Flag as a hard constraint when violated.
    if inp.get("height_m") is not None and inp["height_m"] < 2.5:
        reasons.append(
            f"Ceiling height {inp['height_m']} m is below the 2.5 m NIOSH 2009 threshold for upper-room GUV."
        )

    # Occupant density check: high density with upper-room 254 nm
    # is a red flag for mixing-collapse.  > 5 people per 100 m^2 is
    # the heuristic.  Flag, don't override the recommendation.
    if inp.get("occupants") and inp.get("area_m2"):
        density = inp["occupants"] / inp["area_m2"] * 100.0
        if density > 5.0:
            reasons.append(
                f"Occupant density {density:.1f} per 100 m^2 is high; verify mixing before relying on upper-room GUV."
            )

    technology = tech_pref
    if technology == "auto":
        if pattern == "continuous":
            technology = "far_uvc_222"
        elif pattern == "unoccupied":
            technology = "in_duct_254"
        else:  # intermittent
            technology = "upper_room_254"
        reasons.append(
            f"Auto-selected {technology} based on occupancy pattern '{pattern}'."
        )

    klass = "recommend"
    if technology == "far_uvc_222" and occupied_during:
        a = analyze_far_uvc(inp)
        # TLV budget for intermittent pattern: scale the 8h TLV
        # by the fraction of the day the room is occupied, since
        # people are not present for the empty hours.
        if pattern == "intermittent":
            tlv_budget = C.TLV["far_uvc_222_8h_mJcm2"] * inp["occupancy_fraction"]
        else:
            tlv_budget = a["eye_TLV_8h_mJcm2"]
        if a["eye_dose_8h_mJcm2"] > tlv_budget:
            klass = "avoid"
            reasons.append(
                "Computed eye dose exceeds the ICNIRP 8-hour TLV (scaled by occupancy fraction). Reduce fixture count, increase mounting height, or shorten exposure."
            )
        elif a["tlv_margin"] < 2:
            klass = "conditional"
            reasons.append(
                "Eye dose is within TLV but margin is small (<2x). Recommend field measurement and product-specific photometry."
            )
    if technology == "upper_room_254" and occupied_during:
        a = analyze_upper_room(inp)
        if pattern == "intermittent":
            tlv_budget = C.TLV["uv_254_eye_TWA_mJcm2"] * inp["occupancy_fraction"]
        else:
            tlv_budget = a["eye_TLV_8h_mJcm2"]
        if a["eye_dose_lower_8h_mJcm2"] > tlv_budget:
            klass = "avoid"
            reasons.append(
                "Lower-room irradiance at assumed shielding factor exceeds 8-hour eye TLV (scaled by occupancy). Reassess shielding and louver design."
            )
        elif a["eye_dose_lower_8h_mJcm2"] > 0.5 * tlv_budget:
            klass = "conditional"
            reasons.append(
                f"Lower-room irradiance is within TLV but consumes >50% of the budget (scaled by occupancy). Verify with field measurement."
            )

    if inp.get("mode") == "surface":
        caveats.append(
            "Surface mode is not modeled by this MVP. UV-C for surfaces requires direct line-of-sight, dwell time, and shadowing analysis."
        )
    if technology == "far_uvc_222":
        caveats.append(
            "Far-UVC 222 nm is a rapidly evolving field. Verify against the most recent ACGIH/ICNIRP limits and NIOSH guidance."
        )
        caveats.append(
            "Assumed fixture irradiance is a planning value. Use product-specific photometry for final design."
        )
    if technology == "upper_room_254":
        caveats.append(
            "Upper-room GUV requires ceiling height >= 2.5 m, good air mixing, and proper louver aiming. Without mixing, performance collapses."
        )
        caveats.append(
            "Wall reflectivity strongly affects effective irradiance. Light-colored or metallic ceilings require revised calculations."
        )
    if technology == "in_duct_254":
        caveats.append(
            "In-duct UV treats only air that passes through the AHU. Spaces with low recirculation fraction get little benefit."
        )
        caveats.append(
            "Lamp output degrades over time; design assumes 70% of nominal at end of lamp life."
        )

    return {"technology": technology, "class": klass, "reasons": reasons, "caveats": caveats}
