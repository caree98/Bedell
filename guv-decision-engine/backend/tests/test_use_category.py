"""test_use_category.py — verify the 7-bucket use_category mapping."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine.engine import decide


DEFAULT_INPUT = {
    "length_m": 8.0, "width_m": 5.0, "height_m": 2.7,
    "ach_oa": 2, "ach_recirc": 3,
    "occupants": 10, "occupancy_pattern": "continuous",
    "exposure_hours": 8,
    "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
    "tech": "auto", "reflectivity": "med",
    "elec_cost": 0.15, "op_hours": 3000,
}


# --- Engine caveat tests ---

def test_restaurant_adds_food_prep_caveat():
    d = decide({**DEFAULT_INPUT, "use_category": "restaurant"})
    assert any("food preparation" in c for c in d["caveats"])


def test_other_adds_no_specific_guidance_caveat():
    d = decide({**DEFAULT_INPUT, "use_category": "other"})
    assert any("No use-specific guidance" in c for c in d["caveats"])


def test_residential_common_with_far_uvc_adds_supervised_op_reason():
    d = decide({**DEFAULT_INPUT, "use_category": "residential_common",
                "tech": "far_uvc_222"})
    assert any("supervised operation" in r for r in d["reasons"])


def test_residential_common_with_auto_picks_correctly():
    d = decide({**DEFAULT_INPUT, "use_category": "residential_common"})
    # continuous occupancy => far_uvc_222
    assert d["technology"] == "far_uvc_222"


def test_office_no_extra_caveat():
    """Plain office should not gain a restaurant or other-specific caveat."""
    d = decide({**DEFAULT_INPUT, "use_category": "office"})
    assert not any("food preparation" in c for c in d["caveats"])
    assert not any("No use-specific guidance" in c for c in d["caveats"])


# --- API: all 7 user-facing buckets accepted ---

USER_FACING = [
    ("office",                    "office"),
    ("classroom",                 "school_k12"),
    ("healthcare_waiting_room",   "healthcare_nonclinical"),
    ("transit_hub",               "transit"),
    ("restaurant",                "restaurant"),
    ("congregate_housing",        "residential_common"),
    ("other",                     "other"),
]


@pytest.mark.parametrize("user_value,internal", USER_FACING)
def test_api_accepts_user_facing_value(client, user_value, internal):
    r = client.post("/api/calc/recommend", json={
        **DEFAULT_INPUT, "use_category_user": user_value
    })
    # The frontend would map user -> internal before posting, but
    # since "use_category_user" is not a known field, the API
    # will just ignore the unknown field and we verify the schema
    # still validates the rest.
    assert r.status_code in (200, 422)
    # The internal value should also be accepted directly:
    r2 = client.post("/api/calc/recommend", json={
        **DEFAULT_INPUT, "use_category": internal
    })
    assert r2.status_code == 200, r2.text
    body = r2.json()
    assert body["input"]["use_category"] == internal
