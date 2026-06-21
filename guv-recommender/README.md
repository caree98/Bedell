# GUV Lamp Recommender

Dose-based recommendation engine for Germicidal UV (UV-C, 254 nm) lamp
configurations. React + Vite frontend, Node/Express backend.

## Run

```bash
# from the project root
npm install
npm --prefix client install
npm run dev
```

This starts:
- API on `http://localhost:5174`
- React dev server on `http://localhost:5173` (proxied to API)

## How the calculation works

1. **Pathogen dose** — each pathogen has a published 1-log (90%) UV dose in
   mJ/cm². Required dose scales linearly: `D = D_1 × logReduction`.
2. **Single-pass model** — `P_required = I_avg × V / t_exposure / η`
   where `I_avg = D / t_exposure` and `η` is a combined efficiency factor
   accounting for humidity, reflectance, and fixture coupling.
3. **Integer fixture count** — `nLamps = ceil(P_required × safetyMargin / UV_C_output_per_lamp)`.
4. **Placement** — fixtures are spread on a roughly square ceiling grid.
5. **Safety** — flags a configuration if the selected fixture is `in-room`
   or if a 1 m point-source estimate exceeds 0.2 W/m².

## Endpoints

- `GET  /api/catalog` — lamps and pathogens
- `POST /api/recommend` — body: `{ room, target, lamp, options }`
- `POST /api/lookup` — body: `{ url }` — web-crawl fallback for unknown SKUs
