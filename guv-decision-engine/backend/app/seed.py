"""seed.py — populate the SQLite catalog from JSON seed files.

Run once after schema init:

    python -m app.seed                 # seed the file DB
    GUV_DB=":memory:" python -m app.seed   # seed an in-memory DB
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from . import db as dbmod
from .db import connect, init_schema, cursor


_DATA = Path(__file__).parent / "data"


def _load_json(name: str) -> dict:
    with (_DATA / name).open("r", encoding="utf-8") as f:
        return json.load(f)


def seed(conn: sqlite3.Connection) -> None:
    citations = _load_json("citations.json")["citations"]
    fixtures = _load_json("fixtures.json")["fixtures"]
    units    = _load_json("ventilation_units.json")["units"]

    init_schema(conn)
    # Wipe and refill.  Order matters: child rows first.
    with cursor(conn) as cur:
        cur.execute("DELETE FROM claim")
        cur.execute("DELETE FROM fixture_citation")
        cur.execute("DELETE FROM fixture")
        cur.execute("DELETE FROM ventilation_unit")
        cur.execute("DELETE FROM citation")

        for c in citations:
            cur.execute(
                """INSERT INTO citation (id, type, authors, title, venue, year, url, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (c["id"], c["type"], c.get("authors"), c["title"],
                 c.get("venue"), c.get("year"), c.get("url"), c.get("notes")),
            )

        for f in fixtures:
            cur.execute(
                """INSERT INTO fixture
                   (id, manufacturer, model, category,
                    wavelength_nm_low, wavelength_nm_high,
                    electrical_input_W, uv_c_output_W,
                    irradiance_at_2m_mWcm2, coverage_area_m2,
                    avg_upper_irradiance_mWcm2,
                    duct_cross_section_m2, t_residence_s,
                    claimed_log_reduction_h, claimed_log_reduction_pass,
                    claimed_applications)
                   VALUES (?, ?, ?, ?,
                           ?, ?,
                           ?, ?,
                           ?, ?,
                           ?,
                           ?, ?,
                           ?, ?,
                           ?)""",
                (
                    f["id"], f["manufacturer"], f["model"], f["category"],
                    f.get("wavelength_nm_low"), f.get("wavelength_nm_high"),
                    f.get("electrical_input_W"), f.get("uv_c_output_W"),
                    f.get("irradiance_at_2m_mWcm2"), f.get("coverage_area_m2"),
                    f.get("avg_upper_irradiance_mWcm2"),
                    f.get("duct_cross_section_m2"), f.get("t_residence_s"),
                    f.get("claimed_log_reduction_h"), f.get("claimed_log_reduction_pass"),
                    json.dumps(f.get("claimed_applications", [])),
                ),
            )

            for fc in f.get("fixture_citations", []):
                cur.execute(
                    """INSERT INTO fixture_citation (fixture_id, citation_id, role)
                       VALUES (?, ?, ?)""",
                    (f["id"], fc["citation_id"], fc["role"]),
                )

            for claim in f.get("claims", []):
                cur.execute(
                    """INSERT INTO claim (fixture_id, metric, value, conditions, citation_id)
                       VALUES (?, ?, ?, ?, ?)""",
                    (f["id"], claim["metric"], claim["value"],
                     claim.get("conditions"), claim["citation_id"]),
                )

        for u in units:
            cur.execute(
                """INSERT INTO ventilation_unit
                   (id, manufacturer, model, type,
                    supply_airflow_m3_per_h, outdoor_air_fraction,
                    efficiency_notes, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    u["id"], u["manufacturer"], u["model"], u["type"],
                    u.get("supply_airflow_m3_per_h"),
                    u.get("outdoor_air_fraction"),
                    u.get("efficiency_notes"),
                    u.get("source"),
                ),
            )

        conn.commit()


def main() -> None:
    conn = connect()
    try:
        seed(conn)
        n_f = conn.execute("SELECT COUNT(*) FROM fixture").fetchone()[0]
        n_c = conn.execute("SELECT COUNT(*) FROM citation").fetchone()[0]
        n_cl = conn.execute("SELECT COUNT(*) FROM claim").fetchone()[0]
        n_fc = conn.execute("SELECT COUNT(*) FROM fixture_citation").fetchone()[0]
        print(f"Seeded: {n_f} fixtures, {n_c} citations, {n_cl} claims, {n_fc} fixture-citation links")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
