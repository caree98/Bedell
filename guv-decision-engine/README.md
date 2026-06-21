# GUV Deployment Decision Engine

A neutral decision-support tool for germicidal UV (GUV) and far-UVC
deployment. Targets building owners, facility managers, and public
health officials deciding whether, where, and how to deploy UV-C
air disinfection.

The tool is built around three commitments:

1. **Neutrality.** No products to sell, no agenda to push. Every
   numerical value traces to a cited primary source; no marketing
   copy anywhere in the engine.
2. **Auditable calculations.** The full input dict and analysis
   output are echoed back in the report; the calc-log block shows
   the engine's internal state. A reviewer can reproduce every
   number from the inputs.
3. **Correct logic over visual polish.** Plain HTML, no framework
   styling, no animations. The report is a series of tables, not a
   dashboard.

## Stack

- **Backend:** Python 3.13, FastAPI 0.115, Pydantic 2.10, SQLite.
  The calc engine is a pure-function module with no I/O.
- **Frontend:** React 18, Vite 5, plain CSS. No Tailwind, no
  component library.
- **Database:** single SQLite file (`backend/app/guv.db`), created
  and seeded automatically on first run.

## Layout

```
guv-decision-engine/
├── package.json              # frontend deps
├── vite.config.js            # Vite dev server + /api proxy
├── index.html                # Vite entry
├── src/                       # React frontend
│   ├── main.jsx
│   └── ui/
│       ├── App.jsx
│       ├── InputForm.jsx      # 6 fieldsets: Space, Ventilation, Occupancy, Pathogen, Technology, Cost
│       ├── Report.jsx         # 8 report sections + calc log + disclaimer
│       ├── Catalog.jsx        # fixture + evidence database browser
│       ├── VentilationPanel.jsx
│       ├── api.js             # fetch wrappers
│       ├── units.js           # m/ft/m^2/ft^2/m^3/ft^3/CFM conversions
│       └── styles.css
├── dist/                      # Vite build (served by FastAPI in prod)
└── backend/
    ├── requirements.txt
    ├── pyproject.toml
    ├── run-uvicorn.bat        # convenience launcher
    ├── app/
    │   ├── main.py            # FastAPI app, lifespan, all routes
    │   ├── schemas.py         # Pydantic models
    │   ├── db.py              # SQLite connection + schema bootstrap
    │   ├── seed.py            # JSON -> SQLite loader
    │   ├── catalog.py         # DB queries for fixtures, citations, units
    │   ├── engine/            # pure-function calc + decide (no I/O)
    │   │   ├── constants.py
    │   │   ├── units.py
    │   │   └── engine.py
    │   └── data/
    │       ├── schema.sql     # 5 tables: citation, fixture, claim, fixture_citation, ventilation_unit
    │       ├── fixtures.json  # 6 products
    │       ├── citations.json # 19 primary sources
    │       └── ventilation_units.json  # 6 units (AHU, ERV, DOAS, rooftop)
    └── tests/
        ├── conftest.py        # in-memory SQLite fixture
        ├── test_engine.py     # math, decision logic
        ├── test_use_category.py
        ├── test_occupancy.py
        ├── test_ventilation.py
        ├── test_units.py
        ├── test_api.py        # HTTP round-trips
        └── test_catalog.py    # DB-layer queries
```

## Running

### Backend

```powershell
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

The first request triggers `init_schema` and `seed`; the DB file is
created at `backend/app/guv.db`. If you have a stale `guv.db` from
a prior schema, delete it; the server re-creates and re-seeds
on next start.

### Frontend (dev, with HMR)

In a separate terminal:

```powershell
npm install
npm run dev
# open http://localhost:5173
```

The Vite dev server proxies `/api/*` to `http://localhost:8000`.

### Frontend (production build, served by FastAPI)

```powershell
npm run build
cd backend
python -m uvicorn app.main:app --port 8000
# open http://localhost:8000
```

The built `dist/` is served by FastAPI as a static SPA.

### Tests

```powershell
cd backend
python -m pytest          # 83 tests, ~0.5s
```

Tests use an in-memory SQLite database (see `conftest.py`) and do not
touch the file DB.

## API surface

| Method | Path                              | Purpose                                |
|--------|-----------------------------------|----------------------------------------|
| GET    | `/api/health`                     | Liveness; reports fixture/citation counts |
| POST   | `/api/calc/recommend`             | Run the calc; returns decision + analysis + echoed input |
| GET    | `/api/fixtures`                   | List fixtures; supports `?category=`, `?min_log_h=` |
| GET    | `/api/fixtures/{id}`              | Fixture detail incl. claims and citations |
| GET    | `/api/citations`                  | List citations |
| GET    | `/api/citations/{id}`             | Citation detail incl. reverse lookup |
| GET    | `/api/ventilation_units`          | List ventilation units |
| GET    | `/api/ventilation_units/{id}`     | Unit detail |
| GET    | `/api/citations/_disclaimer`      | Catalog disclaimer text |
| GET    | `/api/ventilation_units/_disclaimer` | Unit-catalog disclaimer |
| GET    | `/`                               | Static React SPA (when `dist/` is present) |

### Calc request shape

The shortest valid request:

```json
{
  "length_m": 8, "width_m": 5, "height_m": 2.7,
  "ach_oa": 2, "ach_recirc": 3,
  "occupants": 10, "occupancy_pattern": "continuous",
  "exposure_hours": 8,
  "use_category": "office",
  "pathogen": "sars_cov_2", "target_log": 1, "mode": "aerosol"
}
```

The schema derives `area_m2` and `volume_m3` from `length_m × width_m`
and `× height_m`. Pass `area_m2` directly for backward compatibility.

For structured ventilation input, supply a `ventilation` block:

```json
{
  "ventilation": {
    "mode": "unit",
    "unit_id": "carrier_39ma_ahu_8000",
    "unit_count": 1
  }
}
```

Three modes:

- `"ach"` — supply `ach_oa_override` (and optional `recirculation_ach`)
- `"unit"` — supply `unit_id` (must be a row in the ventilation catalog)
- `"airflow"` — supply `airflow_m3_per_h` and `airflow_unit` (`"m3_per_h"` or `"cfm"`)

The route handler resolves the ventilation block to numeric `ach_oa` and
`ach_recirc` on the request payload before the engine runs.

## User-facing 7-bucket use-case dropdown

| User-facing value       | Internal `use_category`     |
|-------------------------|------------------------------|
| Office                  | `office`                    |
| Classroom               | `school_k12`                |
| Healthcare Waiting Room | `healthcare_nonclinical`    |
| Transit Hub             | `transit`                   |
| Restaurant              | `restaurant`                |
| Congregate Housing      | `residential_common`        |
| Other                   | `other`                     |

Legacy internal values (`healthcare_clinical`, `correctional`, `shelter`,
`industrial`, `laboratory`) are still accepted at the API for backward
compatibility.

## Engine model

All three technologies use the same well-mixed-room inactivation
form. Aerosol concentration $C(t)$ decays under first-order kinetics
with a rate constant that includes a UV term and an OA-ACH term:

```
k_uv   = k_pathogen × I_breathing_zone     (k in m^2/J, I in W/m^2)
ACH_uv = k_uv × 3600 / ln(10)               (per hour)
```

Equivalently, the equivalent clean-air delivery rate (eCADR) added by
UV is `ACH_uv × room_volume`. ASHRAE 241 §6 uses the same form.

The decision logic selects a technology by `occupancy_pattern`:
- `continuous` (people always present) → `far_uvc_222`
- `intermittent` (system on, people in/out) → `upper_room_254`
- `unoccupied` (system only runs when empty) → `in_duct_254`

TLV check: for intermittent, the 8-hour TLV budget is scaled by the
occupancy fraction (hours/24), because the dose to occupants is the
relevant quantity, not the dose to air.

## Source citations

Every numerical constant in `engine/constants.py` has a `source` field
pointing to a primary reference. The same citations are seeded into
the `citation` table in the database. The evidence-database UI
(`/api/citations`) lets a reviewer inspect the curated set:

- Buonanno et al. 2020 (SARS-CoV-2 222 nm susceptibility)
- Buonanno et al. 2023 (room-scale 222 nm validation)
- Lytle & Sagripanti 2005 (UV-C susceptibility constants)
- ICNIRP 2023 (222 nm 8-h TLV)
- ACGIH 2024 (254 nm TLV-TWA)
- NIOSH/CDC 2009 (upper-room GUV guidance)
- First et al. 2007 (mixing factor)
- IES RP-44-23 (far-UVC 222 nm recommended practice)
- ASHRAE 241-2023 (infectious aerosol control)
- UL 8803 (in-duct UV product safety)
- Riley & Nardell 1989 (TB / upper-room GUV)
- Kujundzic 2006 (in-duct dose-per-pass)
- And 7 manufacturer datasheets (Ushio, Healthe, Philips, Atlantic UV,
  Light Progress, Xenex, Carrier, Trane, Daikin, LG, Lennox)

## Caveats worth flagging

- **Planning only.** All numbers in the report are screening-level
  estimates. Final designs require on-site measurement, photometric
  testing, and review by a qualified UV/airflow professional.
- **The fixture catalog does not constitute a product recommendation.**
  Every entry has a `source` field. The UI says so explicitly.
- **Stale DB after a schema change.** If the server is restarted
  after `schema.sql` is updated, delete `backend/app/guv.db` and
  let the server re-seed. There's no migration system in the MVP.
- **No authentication.** This is a single-tenant tool. Don't expose
  it to the public internet without putting it behind a reverse proxy
  that adds auth.
- **The engine assumes well-mixed rooms.** A room with poor air
  circulation (mixing-collapse in the lower zone) will perform
  worse than the model predicts. The engine flags high occupant
  density as a soft warning, but it cannot detect mixing failures.
