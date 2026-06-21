"""main.py — FastAPI entry point."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from typing import Optional

from contextlib import asynccontextmanager

from .engine import constants, engine as engine_mod
from . import catalog, db as dbmod, seed as seedmod
from .schemas import (
    CalcRequest, CalcResponse, DecisionResponse,
    FixtureSummary, FixtureDetail,
    CitationOut, CitationDetail,
    VentilationUnitOut, VentilationUnitDetail,
)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    conn = dbmod.connect()
    dbmod.init_schema(conn)
    n = conn.execute("SELECT COUNT(*) FROM citation").fetchone()[0]
    if n == 0:
        seedmod.seed(conn)
    app.state.db = conn
    try:
        yield
    finally:
        conn.close()


app = FastAPI(
    title="GUV Deployment Decision Engine",
    description=(
        "A neutral decision-support API for germicidal UV (GUV) and far-UVC deployment. "
        "All recommendations derive from published constants; every constant is cited."
    ),
    version="0.3.0",
    lifespan=_lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _db():
    return app.state.db


# --- Health ---

@app.get("/api/health")
def health() -> dict:
    n_f = _db().execute("SELECT COUNT(*) FROM fixture").fetchone()[0]
    n_c = _db().execute("SELECT COUNT(*) FROM citation").fetchone()[0]
    return {"ok": True, "version": app.version,
            "fixtures": n_f, "citations": n_c}


# --- Calc ---

@app.post("/api/calc/recommend", response_model=CalcResponse)
def recommend(req: CalcRequest) -> CalcResponse:
    inp = req.model_dump()
    # Resolve structured ventilation input (if any) to numeric
    # ach_oa and ach_recirc on the request payload.  This runs
    # after schema validation so the DB lookup is safe.
    if inp.get("ventilation"):
        v = inp["ventilation"]
        if v["mode"] == "ach":
            # ach_oa_override is the user-entered value
            if v.get("ach_oa_override") is not None:
                inp["ach_oa"] = float(v["ach_oa_override"])
            if v.get("recirculation_ach") is not None:
                inp["ach_recirc"] = float(v["recirculation_ach"])
        elif v["mode"] == "unit":
            unit = catalog.get_ventilation_unit(_db(), v["unit_id"])
            if unit is None:
                raise HTTPException(
                    status_code=400,
                    detail=f"ventilation.unit_id '{v['unit_id']}' not found in catalog"
                )
            count = v.get("unit_count") or 1
            # Convert rated supply airflow (m^3/h) to per-room ACH.
            # Volume was derived in m^3 by the schema validator.
            volume = inp.get("volume_m3")
            if not volume:
                raise HTTPException(
                    status_code=400,
                    detail="ventilation.mode=unit requires a room volume"
                )
            supply = (unit.get("supply_airflow_m3_per_h") or 0) * count
            inp["ach_oa"] = supply / volume / 60.0   # per hour
            # For ERV/HRV/DOAS, no recirculation; for AHU/rooftop,
            # use the unit's nominal OA fraction as a hint, but
            # the user can override via `recirculation_ach`.
            if v.get("recirculation_ach") is not None:
                inp["ach_recirc"] = float(v["recirculation_ach"])
            else:
                if unit.get("type") in ("erv", "hrv", "doas"):
                    inp["ach_recirc"] = 0.0
                else:
                    oa = unit.get("outdoor_air_fraction") or 0.20
                    inp["ach_recirc"] = inp["ach_oa"] * (1.0 - oa) / max(oa, 0.01)
        elif v["mode"] == "airflow":
            af = v.get("airflow_m3_per_h")
            if af is None or af <= 0:
                raise HTTPException(
                    status_code=400,
                    detail="ventilation.mode=airflow requires airflow_m3_per_h > 0"
                )
            unit_label = v.get("airflow_unit", "m3_per_h")
            if unit_label == "cfm":
                af = af * 1.699010796  # m^3/h per CFM
            volume = inp.get("volume_m3")
            if not volume:
                raise HTTPException(
                    status_code=400,
                    detail="ventilation.mode=airflow requires a room volume"
                )
            inp["ach_oa"] = af / volume / 60.0
            if v.get("recirculation_ach") is not None:
                inp["ach_recirc"] = float(v["recirculation_ach"])
    decision = engine_mod.decide(inp)
    tech = decision["technology"]
    if tech == "far_uvc_222":
        analysis = engine_mod.analyze_far_uvc(inp)
    elif tech == "upper_room_254":
        analysis = engine_mod.analyze_upper_room(inp)
    elif tech == "in_duct_254":
        analysis = engine_mod.analyze_in_duct(inp)
    else:
        analysis = {}
    # Reflect ventilation-derived ach_oa / ach_recirc back into
    # the echoed `input` block so the client sees the values used.
    echo = req.model_dump()
    if inp.get("ventilation"):
        echo["ach_oa"] = inp["ach_oa"]
        echo["ach_recirc"] = inp["ach_recirc"]
    return CalcResponse(decision=DecisionResponse(**decision),
                        analysis=analysis, input=echo)


# --- Catalog (DB-backed) ---

@app.get("/api/fixtures", response_model=list[FixtureSummary])
def list_fixtures(
    category: Optional[str] = Query(None, description="Filter by category"),
    min_log_h: Optional[float] = Query(None, ge=0, description="Minimum claimed log/h"),
) -> list[FixtureSummary]:
    rows = catalog.list_fixtures(_db(), category=category, min_log_h=min_log_h)
    return [
        FixtureSummary(
            id=r["id"],
            manufacturer=r["manufacturer"],
            model=r["model"],
            category=r["category"],
            wavelength_nm=r["wavelength_nm"],
            claimed_log_reduction_h=r["claimed_log_reduction_h"],
            claimed_log_reduction_pass=r["claimed_log_reduction_pass"],
            source=None,
        )
        for r in rows
    ]


@app.get("/api/fixtures/{fid}", response_model=FixtureDetail)
def get_fixture(fid: str) -> FixtureDetail:
    r = catalog.get_fixture(_db(), fid)
    if r is None:
        raise HTTPException(status_code=404, detail=f"Fixture {fid} not found")
    return FixtureDetail(**r)


# --- Citations ---

@app.get("/api/citations", response_model=list[CitationOut])
def list_citations() -> list[CitationOut]:
    return [CitationOut(**c) for c in catalog.list_citations(_db())]


@app.get("/api/ventilation_units", response_model=list[VentilationUnitOut])
def list_ventilation_units() -> list[VentilationUnitOut]:
    return [VentilationUnitOut(**u) for u in catalog.list_ventilation_units(_db())]


@app.get("/api/ventilation_units/{uid}", response_model=VentilationUnitDetail)
def get_ventilation_unit(uid: str) -> VentilationUnitDetail:
    u = catalog.get_ventilation_unit(_db(), uid)
    if u is None:
        raise HTTPException(status_code=404, detail=f"Unit {uid} not found")
    return VentilationUnitDetail(**u)


@app.get("/api/ventilation_units/_disclaimer")
def ventilation_disclaimer() -> dict:
    return {"disclaimer": (
        "Ventilation unit catalog is planning data from manufacturer spec sheets. "
        "Final sizing requires field measurement of the installed unit."
    )}


@app.get("/api/citations/{cid}", response_model=CitationDetail)
def get_citation(cid: str) -> CitationDetail:
    r = catalog.get_citation(_db(), cid)
    if r is None:
        raise HTTPException(status_code=404, detail=f"Citation {cid} not found")
    return CitationDetail(**r)


@app.get("/api/citations/_disclaimer")
def catalog_disclaimer() -> dict:
    return {"disclaimer": (
        "Catalog and citation database are planning resources. "
        "Final designs require independent photometry under IES LM-92 or equivalent."
    )}


# --- Static React build (production) ---
_DIST = Path(__file__).resolve().parent.parent.parent / "dist"

if _DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(_DIST / "index.html")

    @app.get("/{path:path}")
    def spa(path: str) -> FileResponse:
        candidate = _DIST / path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_DIST / "index.html")
