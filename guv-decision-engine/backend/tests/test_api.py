"""test_api.py — HTTP-level tests for the FastAPI app."""

from __future__ import annotations


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["fixtures"] >= 4
    assert body["citations"] >= 4


def test_recommend_round_trip(client):
    payload = {
        "volume_m3": 100, "area_m2": 40, "height_m": 2.7,
        "ach_oa": 2, "ach_recirc": 3,
        "occupied": "yes", "occupants": 10, "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto", "reflectivity": "med",
        "elec_cost": 0.15, "op_hours": 3000,
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["decision"]["technology"] == "far_uvc_222"
    assert "fixtures" in body["analysis"]
    assert body["analysis"]["fixtures"] >= 1


def test_recommend_upper_room_mixed(client):
    payload = {
        "volume_m3": 100, "area_m2": 40, "height_m": 2.7,
        "ach_oa": 2, "ach_recirc": 3,
        "occupied": "mixed", "occupants": 10, "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol",
        "tech": "auto", "reflectivity": "med",
        "elec_cost": 0.15, "op_hours": 3000,
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 200
    assert r.json()["decision"]["technology"] == "upper_room_254"


def test_recommend_in_duct_unoccupied(client):
    payload = {
        "volume_m3": 100, "area_m2": 40, "height_m": 2.7,
        "ach_oa": 2, "ach_recirc": 3,
        "occupied": "no", "occupants": 0, "exposure_hours": 0,
        "use_category": "industrial",
        "pathogen": "sars_cov_2", "target_log": 2, "mode": "aerosol",
        "tech": "auto", "reflectivity": "low",
        "elec_cost": 0.15, "op_hours": 8760,
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 200
    assert r.json()["decision"]["technology"] == "in_duct_254"


def test_fixtures_list(client):
    r = client.get("/api/fixtures")
    assert r.status_code == 200
    body = r.json()
    assert len(body) >= 4
    for f in body:
        assert "id" in f and "manufacturer" in f


def test_fixtures_filter_by_category(client):
    r = client.get("/api/fixtures", params={"category": "far_uvc_222"})
    assert r.status_code == 200
    body = r.json()
    assert len(body) >= 1
    for f in body:
        assert f["category"] == "far_uvc_222"


def test_fixtures_filter_by_min_log_h(client):
    r = client.get("/api/fixtures", params={"min_log_h": 2.0})
    assert r.status_code == 200
    body = r.json()
    for f in body:
        assert (f.get("claimed_log_reduction_h") or 0) >= 2.0


def test_fixtures_get_one_with_claims_and_citations(client):
    r = client.get("/api/fixtures/ushio_b1x222")
    assert r.status_code == 200
    body = r.json()
    assert body["manufacturer"] == "Ushio"
    assert isinstance(body.get("claims"), list) and len(body["claims"]) >= 1
    assert isinstance(body.get("citations"), list) and len(body["citations"]) >= 1
    # Every claim must have a citation_id
    for c in body["claims"]:
        assert "citation_id" in c
    # Every citation must be one of the seeded ones
    citation_ids = {c["id"] for c in body["citations"]}
    assert citation_ids <= set(_seeded_citation_ids())


def test_fixtures_404(client):
    r = client.get("/api/fixtures/does_not_exist")
    assert r.status_code == 404


def test_citations_list(client):
    r = client.get("/api/citations")
    assert r.status_code == 200
    body = r.json()
    assert len(body) >= 4
    ids = {c["id"] for c in body}
    assert "buonanno_2020" in ids
    assert "icnirp_2023" in ids


def test_citation_get_with_referenced_by(client):
    r = client.get("/api/citations/buonanno_2023")
    assert r.status_code == 200
    body = r.json()
    assert body["title"].startswith("Far-UVC light")
    assert "referenced_by" in body
    assert any(fb["fixture_id"] == "ushio_b1x222" for fb in body["referenced_by"])


def test_citation_404(client):
    r = client.get("/api/citations/does_not_exist")
    assert r.status_code == 404


def test_validation_error_on_bad_pathogen(client):
    payload = {
        "volume_m3": 100, "area_m2": 40, "height_m": 2.7,
        "ach_oa": 2, "ach_recirc": 3,
        "occupied": "yes", "occupants": 10, "exposure_hours": 8,
        "use_category": "office",
        "pathogen": "this_is_not_a_pathogen",
        "target_log": 1, "mode": "aerosol",
        "tech": "auto",
    }
    r = client.post("/api/calc/recommend", json=payload)
    assert r.status_code == 422


def _seeded_citation_ids():
    """The seeded citations live in app/data/citations.json."""
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parent.parent / "app" / "data" / "citations.json"
    return [c["id"] for c in json.loads(p.read_text())["citations"]]
