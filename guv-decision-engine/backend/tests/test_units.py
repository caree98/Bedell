"""test_units.py — verify unit conversion + length/width derivation."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine.units import (
    M_PER_FT, FT_PER_M, ft_to_m, m_to_ft, ft2_to_m2, m2_to_ft2,
    ft3_to_m3, m3_to_ft3,
)


def test_foot_definition():
    assert ft_to_m(1.0) == pytest.approx(0.3048, abs=1e-12)
    assert m_to_ft(0.3048) == pytest.approx(1.0, abs=1e-12)


def test_round_trip_m_ft():
    for x in [1.0, 3.5, 10.0, 100.0]:
        assert m_to_ft(ft_to_m(x)) == pytest.approx(x, abs=1e-9)


def test_area_conversion():
    # 1 ft^2 = 0.09290304 m^2 (exact)
    assert ft2_to_m2(1.0) == pytest.approx(0.09290304, abs=1e-12)
    assert m2_to_ft2(1.0) == pytest.approx(10.7639104167, abs=1e-9)


def test_volume_conversion():
    # 1 ft^3 = 0.0283168466 m^3 (exact)
    assert ft3_to_m3(1.0) == pytest.approx(0.028316846592, abs=1e-12)


def test_typical_imperial_room():
    # 20 ft x 30 ft x 10 ft = 6000 ft^2, 60000 ft^3
    # = 185.8 m^2, 1699.0 m^3
    L = ft_to_m(20.0)
    W = ft_to_m(30.0)
    H = ft_to_m(10.0)
    A = L * W
    V = A * H
    assert A == pytest.approx(55.74, abs=0.01)  # 20*30 * 0.3048^2 = 55.742 m^2
    assert V == pytest.approx(169.9, abs=0.05)   # A * 10 ft -> m^3


# --- API-level: schema derivation ---

def test_api_accepts_length_width_only(client):
    payload = {
        "length_m": 8.0, "width_m": 5.0, "height_m": 2.7,
        "ach_oa": 2, "ach_recirc": 3,
        "occupancy_pattern": "continuous", "occupants": 10, "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto", "reflectivity": "med",
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    # area_m2 = 8 * 5 = 40, volume = 108
    assert body["input"]["area_m2"] == 40.0
    assert body["input"]["volume_m3"] == 108.0
    # Should pick far-UVC for occupied office
    assert body["decision"]["technology"] == "far_uvc_222"


def test_api_accepts_area_only_legacy_path(client):
    payload = {
        "area_m2": 40.0, "height_m": 2.7,
        "ach_oa": 2, "ach_recirc": 3,
        "occupancy_pattern": "continuous", "occupants": 10, "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto", "reflectivity": "med",
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 200
    assert r.json()["input"]["volume_m3"] == pytest.approx(108.0)


def test_api_rejects_request_with_no_space_dimensions(client):
    payload = {
        "height_m": 2.7,
        "ach_oa": 2, "ach_recirc": 3,
        "occupancy_pattern": "continuous", "occupants": 10, "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto",
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 422


def test_api_explicit_area_overrides_length_width(client):
    """If both length/width and area are given, area wins (per the
    validator behavior of only filling when None)."""
    payload = {
        "length_m": 10.0, "width_m": 10.0, "area_m2": 25.0, "height_m": 3.0,
        "ach_oa": 2, "ach_recirc": 3,
        "occupancy_pattern": "continuous", "occupants": 10, "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto", "reflectivity": "med",
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 200
    # area_m2 stays at 25.0 (user-supplied); volume = 75
    assert r.json()["input"]["area_m2"] == 25.0
    assert r.json()["input"]["volume_m3"] == 75.0

