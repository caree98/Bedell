"""test_catalog.py — DB-layer tests (in-memory SQLite)."""

from __future__ import annotations

import pytest

from app import catalog, db as dbmod, seed as seedmod


@pytest.fixture
def db():
    conn = dbmod.connect(":memory:")
    dbmod.init_schema(conn)
    seedmod.seed(conn)
    yield conn
    conn.close()


def test_seeded_counts(db):
    n_f = db.execute("SELECT COUNT(*) FROM fixture").fetchone()[0]
    n_c = db.execute("SELECT COUNT(*) FROM citation").fetchone()[0]
    n_cl = db.execute("SELECT COUNT(*) FROM claim").fetchone()[0]
    n_fc = db.execute("SELECT COUNT(*) FROM fixture_citation").fetchone()[0]
    assert n_f == 6
    assert n_c >= 13         # 13 curated + datasheets
    assert n_cl >= 6
    assert n_fc >= 12


def test_list_fixtures(db):
    fs = catalog.list_fixtures(db)
    assert len(fs) == 6
    assert all("id" in f and "manufacturer" in f for f in fs)


def test_list_fixtures_category_filter(db):
    fs = catalog.list_fixtures(db, category="far_uvc_222")
    assert all(f["category"] == "far_uvc_222" for f in fs)
    assert len(fs) >= 1


def test_list_fixtures_min_log_h(db):
    fs = catalog.list_fixtures(db, min_log_h=2.0)
    for f in fs:
        assert (f["claimed_log_reduction_h"] or 0) >= 2.0


def test_get_fixture_includes_claims_and_citations(db):
    f = catalog.get_fixture(db, "ushio_b1x222")
    assert f is not None
    assert f["manufacturer"] == "Ushio"
    assert len(f["claims"]) >= 1
    assert len(f["citations"]) >= 1
    for c in f["citations"]:
        assert c["role"] in {"datasheet", "performance", "safety", "catalog"}


def test_get_fixture_404(db):
    assert catalog.get_fixture(db, "nope") is None


def test_claim_links_to_real_citation(db):
    f = catalog.get_fixture(db, "philips_tuv_30w_upper")
    claim_cits = {c["citation_id"] for c in f["claims"]}
    fixture_cits = {c["id"] for c in f["citations"]}
    # Every claim must reference a citation that the fixture is
    # actually linked to.
    assert claim_cits <= fixture_cits


def test_citation_referenced_by_is_symmetric(db):
    f = catalog.get_fixture(db, "ushio_b1x222")
    for c in f["citations"]:
        cd = catalog.get_citation(db, c["id"])
        assert cd is not None
        assert any(rb["fixture_id"] == "ushio_b1x222" for rb in cd["referenced_by"])


def test_citation_detail_includes_url(db):
    cd = catalog.get_citation(db, "icnirp_2023")
    assert cd["url"].startswith("https://")
    assert cd["year"] == 2023
    assert cd["type"] == "standard"
