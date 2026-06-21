-- schema.sql
-- ---------------------------------------------------------------
-- GUV Deployment Decision Engine — SQLite schema
--
-- Tables:
--   citation     — a paper, standard, or manufacturer datasheet
--   fixture      — a specific product (or product family) with
--                  published photometry
--   claim        — a single performance claim attached to a fixture
--                  (e.g. "1.7 log/h in 40 m^2 office")
--   fixture_citation — many-to-many: which citations support a fixture
--                  as a whole (cataloging) versus specific claims
--                  (see claim.citation_id)
--
-- This is a small, auditable schema.  Every performance number on
-- every fixture points at a citation.  No floating claims.
-- ---------------------------------------------------------------

CREATE TABLE IF NOT EXISTS citation (
  id           TEXT PRIMARY KEY,             -- short slug, e.g. 'icnirp_2023'
  type         TEXT NOT NULL,                -- 'standard' | 'paper' | 'datasheet' | 'guidance'
  authors      TEXT,
  title        TEXT NOT NULL,
  venue        TEXT,                         -- journal / standard body / manufacturer
  year         INTEGER,
  url          TEXT,
  notes        TEXT
);

CREATE TABLE IF NOT EXISTS fixture (
  id                    TEXT PRIMARY KEY,    -- short slug, e.g. 'ushio_b1x222'
  manufacturer          TEXT NOT NULL,
  model                 TEXT NOT NULL,
  category              TEXT NOT NULL,       -- 'far_uvc_222' | 'upper_room_254' | 'in_duct_254' | 'pulsed_xenon_unoccupied' | ...
  wavelength_nm_low     INTEGER,             -- null if N/A or pulsed broadband
  wavelength_nm_high    INTEGER,
  electrical_input_W    REAL,
  uv_c_output_W         REAL,
  irradiance_at_2m_mWcm2 REAL,               -- planning value for far-UVC breathing zone
  coverage_area_m2      REAL,                -- planning area per fixture
  avg_upper_irradiance_mWcm2 REAL,            -- planning value for upper-room
  duct_cross_section_m2 REAL,                -- in-duct
  t_residence_s         REAL,                -- in-duct
  claimed_log_reduction_h REAL,               -- headline performance number
  claimed_log_reduction_pass REAL,            -- in-duct per pass
  claimed_applications  TEXT,                -- JSON array
  archived              INTEGER NOT NULL DEFAULT 0   -- 1 = superseded/withdrawn
);

CREATE TABLE IF NOT EXISTS ventilation_unit (
  id                  TEXT PRIMARY KEY,      -- slug, e.g. 'carrier_39ma_ahu'
  manufacturer        TEXT NOT NULL,
  model               TEXT NOT NULL,
  type                TEXT NOT NULL,         -- 'ahu' | 'erv' | 'hrv' | 'doas' | 'rooftop'
  supply_airflow_m3_per_h  REAL,             -- rated supply at full speed
  outdoor_air_fraction    REAL,              -- 0–1, default OA fraction at the unit
  efficiency_notes        TEXT,
  source                 TEXT,
  archived                INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_ventilation_type ON ventilation_unit(type);

CREATE TABLE IF NOT EXISTS claim (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  fixture_id    TEXT NOT NULL REFERENCES fixture(id) ON DELETE CASCADE,
  metric        TEXT NOT NULL,               -- 'log_reduction_h' | 'log_reduction_pass' | 'coverage_m2' | ...
  value         REAL NOT NULL,
  conditions    TEXT,                        -- free text, e.g. "40 m^2 office, 8 h occupancy"
  citation_id   TEXT NOT NULL REFERENCES citation(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS fixture_citation (
  fixture_id   TEXT NOT NULL REFERENCES fixture(id) ON DELETE CASCADE,
  citation_id  TEXT NOT NULL REFERENCES citation(id) ON DELETE CASCADE,
  role         TEXT NOT NULL DEFAULT 'catalog',  -- 'catalog' | 'photometry' | 'safety'
  PRIMARY KEY (fixture_id, citation_id, role)
);

CREATE INDEX IF NOT EXISTS idx_fixture_category ON fixture(category);
CREATE INDEX IF NOT EXISTS idx_claim_fixture     ON claim(fixture_id);
