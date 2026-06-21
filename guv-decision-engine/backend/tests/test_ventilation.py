"""test_ventilation.py — verify the structured ventilation input."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _base_payload(**overrides):
    p = {
        "length_m": 8.0, "width_m": 5.0, "height_m": 2.7,   # volume = 108
        "occupants": 10, "occupancy_pattern": "continuous", "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto", "reflectivity": "med",
    }
    p.update(overrides)
    return p


# --- Direct ACH mode (backward compat) ---

def test_legacy_ach_field_still_works(client):
    """Requests that send ach_oa directly should still work without
    a ventilation block."""
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=2, ach_recirc=3,
    ))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["input"]["ach_oa"] == 2.0
    assert body["input"]["ach_recirc"] == 3.0


# --- Unit mode ---

def test_unit_mode_ahu_derives_ach(client):
    """Carrier 39MA AHU: 8000 m^3/h supply, room 108 m^3.
    Expected ach_oa = 8000 / 108 / 60 = 1.235."""
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=0,
        ventilation={
            "mode": "unit", "unit_id": "carrier_39ma_ahu_8000", "unit_count": 1
        }
    ))
    assert r.status_code == 200, r.text
    body = r.json()
    assert abs(body["input"]["ach_oa"] - 1.235) < 0.01, f"got {body['input']['ach_oa']}"


def test_unit_mode_erv_sets_recirc_to_zero(client):
    """Daikin MODS ERV is 100% OA, so recirculation must be 0."""
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=99,
        ventilation={
            "mode": "unit", "unit_id": "daikin_mods_erv", "unit_count": 1
        }
    ))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["input"]["ach_recirc"] == 0.0


def test_unit_mode_unknown_unit_returns_400(client):
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=0,
        ventilation={"mode": "unit", "unit_id": "does_not_exist"}
    ))
    assert r.status_code == 400


def test_unit_mode_recirculation_override(client):
    """User can override the auto-derived recirculation."""
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=0,
        ventilation={
            "mode": "unit", "unit_id": "carrier_39ma_ahu_8000",
            "recirculation_ach": 5.0
        }
    ))
    assert r.status_code == 200
    assert r.json()["input"]["ach_recirc"] == 5.0


# --- Airflow mode ---

def test_airflow_mode_m3_per_h_derives_ach(client):
    """1000 m^3/h into 108 m^3 room => 1000/108/60 = 0.154 ACH."""
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=0,
        ventilation={
            "mode": "airflow", "airflow_m3_per_h": 1000.0,
            "airflow_unit": "m3_per_h"
        }
    ))
    assert r.status_code == 200
    assert abs(r.json()["input"]["ach_oa"] - 0.154) < 0.01


def test_airflow_mode_cfm_converts_to_m3_per_h(client):
    """1000 CFM = 1699 m^3/h => 1699/108/60 = 0.262 ACH."""
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=0,
        ventilation={
            "mode": "airflow", "airflow_m3_per_h": 1000.0,
            "airflow_unit": "cfm"
        }
    ))
    assert r.status_code == 200
    assert abs(r.json()["input"]["ach_oa"] - 0.262) < 0.01


def test_airflow_mode_zero_raises_400(client):
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=0,
        ventilation={"mode": "airflow", "airflow_m3_per_h": 0}
    ))
    assert r.status_code == 400


# --- "ach" structured mode ---

def test_structured_ach_mode(client):
    """Same as legacy but inside a ventilation block."""
    r = client.post("/api/calc/recommend", json=_base_payload(
        ach_oa=0, ach_recirc=0,
        ventilation={"mode": "ach", "ach_oa_override": 1.5,
                     "recirculation_ach": 2.5}
    ))
    assert r.status_code == 200
    body = r.json()
    assert body["input"]["ach_oa"] == 1.5
    assert body["input"]["ach_recirc"] == 2.5


# --- Ventilation unit catalog endpoints ---

def test_ventilation_only_request(client):
    """A request that supplies ONLY the structured ventilation block
    (no legacy ach_oa/ach_recirc) should still validate and run."""
    payload = {
        "length_m": 8, "width_m": 5, "height_m": 2.7,
        "occupants": 10, "occupancy_pattern": "continuous", "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto", "reflectivity": "med",
        "ventilation": {"mode": "unit", "unit_id": "carrier_39ma_ahu_8000"},
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert abs(body["input"]["ach_oa"] - 1.235) < 0.01


def test_list_ventilation_units(client):
    r = client.get("/api/ventilation_units")
    assert r.status_code == 200
    body = r.json()
    assert len(body) >= 4
    assert any(u["type"] == "ahu" for u in body)
    assert any(u["type"] == "erv" for u in body)


def test_get_ventilation_unit(client):
    r = client.get("/api/ventilation_units/daikin_mods_erv")
    assert r.status_code == 200
    assert r.json()["outdoor_air_fraction"] == 1.0


def test_get_ventilation_unit_404(client):
    r = client.get("/api/ventilation_units/does_not_exist")
    assert r.status_code == 404
