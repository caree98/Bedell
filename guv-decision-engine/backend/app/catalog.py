"""catalog.py — DB-backed catalog queries.

Replaces the JSON-only catalog from the previous MVP.  Public API:

    list_fixtures(conn, category=None, min_log_h=None) -> list[dict]
    get_fixture(conn, fid) -> dict | None
    list_citations(conn) -> list[dict]
    get_citation(conn, cid) -> dict | None
    get_claims_for_fixture(conn, fid) -> list[dict]
    get_citations_for_fixture(conn, fid) -> list[dict]
"""

from __future__ import annotations

import json
import sqlite3
from typing import Optional


# --- helpers ---

def _row_to_fixture(row: sqlite3.Row) -> dict:
    apps_raw = row["claimed_applications"]
    try:
        apps = json.loads(apps_raw) if apps_raw else []
    except json.JSONDecodeError:
        apps = []
    return {
        "id": row["id"],
        "manufacturer": row["manufacturer"],
        "model": row["model"],
        "category": row["category"],
        "wavelength_nm": _wavelength(row),
        "electrical_input_W": row["electrical_input_W"],
        "uv_c_output_W": row["uv_c_output_W"],
        "irradiance_at_2m_mWcm2": row["irradiance_at_2m_mWcm2"],
        "coverage_area_m2": row["coverage_area_m2"],
        "avg_upper_irradiance_mWcm2": row["avg_upper_irradiance_mWcm2"],
        "duct_cross_section_m2": row["duct_cross_section_m2"],
        "t_residence_s": row["t_residence_s"],
        "claimed_log_reduction_h": row["claimed_log_reduction_h"],
        "claimed_log_reduction_pass": row["claimed_log_reduction_pass"],
        "claimed_applications": apps,
        "archived": bool(row["archived"]),
    }


def _wavelength(row: sqlite3.Row):
    lo, hi = row["wavelength_nm_low"], row["wavelength_nm_high"]
    if lo is None and hi is None:
        return None
    if lo == hi:
        return lo
    return [lo, hi]


def _row_to_citation(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "type": row["type"],
        "authors": row["authors"],
        "title": row["title"],
        "venue": row["venue"],
        "year": row["year"],
        "url": row["url"],
        "notes": row["notes"],
    }


# --- fixture queries ---

def list_fixtures(
    conn: sqlite3.Connection,
    category: Optional[str] = None,
    min_log_h: Optional[float] = None,
) -> list[dict]:
    sql = "SELECT * FROM fixture WHERE archived = 0"
    params: list = []
    if category:
        sql += " AND category = ?"
        params.append(category)
    if min_log_h is not None:
        sql += " AND claimed_log_reduction_h >= ?"
        params.append(min_log_h)
    sql += " ORDER BY manufacturer, model"
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_fixture(r) for r in rows]


def get_fixture(conn: sqlite3.Connection, fid: str) -> dict | None:
    row = conn.execute("SELECT * FROM fixture WHERE id = ?", (fid,)).fetchone()
    if row is None:
        return None
    out = _row_to_fixture(row)
    out["claims"] = get_claims_for_fixture(conn, fid)
    out["citations"] = get_citations_for_fixture(conn, fid)
    return out


def get_claims_for_fixture(conn: sqlite3.Connection, fid: str) -> list[dict]:
    rows = conn.execute(
        """SELECT id, metric, value, conditions, citation_id
           FROM claim WHERE fixture_id = ? ORDER BY id""",
        (fid,),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "metric": r["metric"],
            "value": r["value"],
            "conditions": r["conditions"],
            "citation_id": r["citation_id"],
        }
        for r in rows
    ]


def get_citations_for_fixture(conn: sqlite3.Connection, fid: str) -> list[dict]:
    rows = conn.execute(
        """SELECT c.id, c.type, c.authors, c.title, c.venue, c.year, c.url, c.notes,
                  fc.role
           FROM citation c
           JOIN fixture_citation fc ON fc.citation_id = c.id
           WHERE fc.fixture_id = ?
           ORDER BY fc.role, c.year DESC, c.id""",
        (fid,),
    ).fetchall()
    out = []
    for r in rows:
        d = _row_to_citation(r)
        d["role"] = r["role"]
        out.append(d)
    return out


# --- citation queries ---

def list_citations(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM citation ORDER BY year DESC, id"
    ).fetchall()
    return [_row_to_citation(r) for r in rows]


def list_ventilation_units(conn: sqlite3.Connection) -> list[dict]:
    """Return all non-archived ventilation units."""
    rows = conn.execute(
        "SELECT * FROM ventilation_unit WHERE archived = 0 "
        "ORDER BY manufacturer, model"
    ).fetchall()
    return [
        {
            "id": r["id"],
            "manufacturer": r["manufacturer"],
            "model": r["model"],
            "type": r["type"],
            "supply_airflow_m3_per_h": r["supply_airflow_m3_per_h"],
            "outdoor_air_fraction": r["outdoor_air_fraction"],
            "efficiency_notes": r["efficiency_notes"],
            "source": r["source"] if "source" in r.keys() else None,
        }
        for r in rows
    ]


def get_ventilation_unit(conn: sqlite3.Connection, uid: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM ventilation_unit WHERE id = ?", (uid,)
    ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "manufacturer": row["manufacturer"],
        "model": row["model"],
        "type": row["type"],
        "supply_airflow_m3_per_h": row["supply_airflow_m3_per_h"],
        "outdoor_air_fraction": row["outdoor_air_fraction"],
        "efficiency_notes": row["efficiency_notes"],
        "source": row["source"] if "source" in row.keys() else None,
    }


def get_citation(conn: sqlite3.Connection, cid: str) -> dict | None:
    row = conn.execute("SELECT * FROM citation WHERE id = ?", (cid,)).fetchone()
    if row is None:
        return None
    out = _row_to_citation(row)
    # Which fixtures cite this?
    rows = conn.execute(
        """SELECT f.id, f.manufacturer, f.model, fc.role
           FROM fixture f
           JOIN fixture_citation fc ON fc.fixture_id = f.id
           WHERE fc.citation_id = ?""",
        (cid,),
    ).fetchall()
    out["referenced_by"] = [
        {"fixture_id": r["id"], "manufacturer": r["manufacturer"],
         "model": r["model"], "role": r["role"]}
        for r in rows
    ]
    return out
