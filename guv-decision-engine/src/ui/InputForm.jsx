import { useState, useEffect, useMemo } from 'react';
import { ftToM } from './units.js';
import './InputForm.css';

const USE_CATEGORIES = [
  ['office',                  'Office',                       'office'],
  ['classroom',               'Classroom',                    'school_k12'],
  ['healthcare_waiting_room', 'Healthcare Waiting Room',      'healthcare_nonclinical'],
  ['transit_hub',             'Transit Hub',                  'transit'],
  ['restaurant',              'Restaurant',                   'restaurant'],
  ['congregate_housing',      'Congregate Housing',           'residential_common'],
  ['other',                   'Other',                        'other']
];

const PATHOGENS = [
  ['sars_cov_2',          'SARS-CoV-2 (aerosol)'],
  ['influenza_a',         'Influenza A (aerosol)'],
  ['measles',             'Measles virus (aerosol)'],
  ['tb_bovis',            'M. tuberculosis surrogate (M. bovis BCG, aerosol)'],
  ['staph_aureus',        'S. aureus (aerosol)'],
  ['aspergillus',         'Aspergillus fumigatus (spore)'],
  ['general_respiratory', 'General respiratory virus surrogate']
];

const OCCUPANCY_PATTERNS = [
  ['continuous',    'Continuous — people present whenever the system runs'],
  ['intermittent',  'Intermittent — system runs all day; people present only part of the time'],
  ['unoccupied',    'Unoccupied — system runs only when the room is empty']
];

const VENT_MODES = [
  ['ach',     'ACH directly — enter outdoor-air and recirculation ACH'],
  ['unit',    'Ventilation unit — pick a model from the catalog'],
  ['airflow', 'Airflow — enter supply airflow (m³/h or CFM)']
];

const UI_TO_METRIC = {
  length: { metric: (x) => x, imperial: ftToM },
  width:  { metric: (x) => x, imperial: ftToM },
  height: { metric: (x) => x, imperial: ftToM },
};

const CFM_TO_M3H = 1.699010796;   // exact, 1 ft^3/min * 60 * 0.0283168466


export default function InputForm({ initial, onSubmit, busy, error, ventilationUnits = [] }) {
  const [units, setUnits] = useState(initial.units || 'metric');
  const [v, setV] = useState(() => ({
    length: initial.length_m ?? 8.0,
    width:  initial.width_m  ?? 5.0,
    height: initial.height_m ?? 2.7,
  }));

  // Backfill from initial: which ventilation mode did they use?
  // If ach_oa was supplied in the legacy shape and no ventilation
  // block was given, default to "ach".  Otherwise honor the block.
  const initialVent = initial.ventilation || {};
  const [ventMode, setVentMode]   = useState(initialVent.mode    || 'ach');
  const [ventUnitId, setVentUnitId]   = useState(initialVent.unit_id       || '');
  const [ventUnitCount, setVentUnitCount] = useState(initialVent.unit_count || 1);
  const [ventAirflow, setVentAirflow] = useState(initialVent.airflow_m3_per_h ?? '');
  const [ventAirflowUnit, setVentAirflowUnit] = useState(initialVent.airflow_unit || 'm3_per_h');
  const [ventAch, setVentAch]     = useState(initialVent.ach_oa_override ?? initial.ach_oa ?? 2);
  const [ventRecircAch, setVentRecircAch] = useState(
    initialVent.recirculation_ach != null ? initialVent.recirculation_ach : (initial.ach_recirc ?? 3)
  );

  // User-facing use-category (mapped to internal on submit)
  const initialUserCategory = (() => {
    const match = USE_CATEGORIES.find(([_, __, internal]) => internal === initial.use_category);
    return match ? match[0] : 'office';
  })();
  const [rest, setRest] = useState(() => ({
    ach_oa:         initial.ach_oa ?? 2,
    ach_recirc:     initial.ach_recirc ?? 3,
    occupants:      initial.occupants ?? 10,
    occupancy_pattern:        initial.occupancy_pattern ?? 'continuous',
    occupancy_hours_per_day:  initial.occupancy_hours_per_day ?? '',
    exposure_hours: initial.exposure_hours ?? 8,
    use_category_user: initialUserCategory,
    pathogen:       initial.pathogen ?? 'sars_cov_2',
    target_log:     initial.target_log ?? 1,
    mode:           initial.mode ?? 'aerosol',
    tech:           initial.tech ?? 'auto',
    reflectivity:   initial.reflectivity ?? 'med',
    elec_cost:      initial.elec_cost ?? 0.15,
    op_hours:       initial.op_hours ?? 3000
  }));

  useEffect(() => {
    setV(v => ({
      length: roundTo(v.length, 2),
      width:  roundTo(v.width,  2),
      height: roundTo(v.height, 2)
    }));
  }, [units]);

  function update(field, value) { setRest(prev => ({ ...prev, [field]: value })); }
  function updateDim(field, value) { setV(prev => ({ ...prev, [field]: value })); }
  const num = (field) => (e) => update(field, Number(e.target.value));
  const numDim = (field) => (e) => updateDim(field, Number(e.target.value));

  // Derived values for live preview of ventilation
  const roomVolumeM3 = useMemo(() => {
    const f = UI_TO_METRIC.length[units];
    return f(v.length) * f(v.width) * f(v.height);
  }, [v, units]);

  const ventilationPreview = useMemo(() => {
    if (!roomVolumeM3) return null;
    if (ventMode === 'ach') {
      return { ach_oa: Number(ventAch) || 0, ach_recirc: Number(ventRecircAch) || 0,
               source: 'ach' };
    }
    if (ventMode === 'unit') {
      const u = ventilationUnits.find(x => x.id === ventUnitId);
      if (!u) return { ach_oa: 0, ach_recirc: 0, source: 'unit', error: 'no unit selected' };
      const supply = (u.supply_airflow_m3_per_h || 0) * (Number(ventUnitCount) || 1);
      const ach_oa = supply / roomVolumeM3 / 60.0;
      let ach_recirc;
      if (Number.isFinite(Number(ventRecircAch))) {
        ach_recirc = Number(ventRecircAch);
      } else if (['erv', 'hrv', 'doas'].includes(u.type)) {
        ach_recirc = 0;
      } else {
        const oa = u.outdoor_air_fraction || 0.20;
        ach_recirc = ach_oa * (1 - oa) / Math.max(oa, 0.01);
      }
      return { ach_oa, ach_recirc, source: 'unit', unit: u };
    }
    if (ventMode === 'airflow') {
      const af = Number(ventAirflow) || 0;
      const m3h = ventAirflowUnit === 'cfm' ? af * CFM_TO_M3H : af;
      const ach_oa = m3h / roomVolumeM3 / 60.0;
      const ach_recirc = Number.isFinite(Number(ventRecircAch)) ? Number(ventRecircAch) : 0;
      return { ach_oa, ach_recirc, source: 'airflow',
               airflow: { value: af, unit: ventAirflowUnit, m3h } };
    }
    return null;
  }, [ventMode, ventUnitId, ventUnitCount, ventAirflow, ventAirflowUnit,
      ventAch, ventRecircAch, roomVolumeM3, ventilationUnits]);

  function handleSubmit(e) {
    e.preventDefault();
    const f = UI_TO_METRIC.length[units];
    // Map user-facing use-category bucket to internal value.
    const cat = USE_CATEGORIES.find(([k]) => k === rest.use_category_user);
    const internalCategory = cat ? cat[2] : 'office';

    // Build the structured ventilation block
    const ventilation = { mode: ventMode };
    if (ventMode === 'ach') {
      ventilation.ach_oa_override = Number(ventAch);
      if (Number.isFinite(Number(ventRecircAch))) {
        ventilation.recirculation_ach = Number(ventRecircAch);
      }
    } else if (ventMode === 'unit') {
      ventilation.unit_id       = ventUnitId;
      ventilation.unit_count    = Number(ventUnitCount) || 1;
      if (Number.isFinite(Number(ventRecircAch))) {
        ventilation.recirculation_ach = Number(ventRecircAch);
      }
    } else if (ventMode === 'airflow') {
      ventilation.airflow_m3_per_h = Number(ventAirflow) || 0;
      ventilation.airflow_unit     = ventAirflowUnit;
      if (Number.isFinite(Number(ventRecircAch))) {
        ventilation.recirculation_ach = Number(ventRecircAch);
      }
    }

    const payload = {
      ...rest,
      length_m: f(v.length),
      width_m:  f(v.width),
      height_m: f(v.height),
      // Always send the structured ventilation block; the server
      // derives ach_oa / ach_recirc from it.  We also send the
      // legacy fields as a fallback (the schema accepts either).
      ach_oa:     ventilationPreview?.ach_oa     ?? 0,
      ach_recirc: ventilationPreview?.ach_recirc ?? 0,
      occupancy_hours_per_day:
        rest.occupancy_pattern === 'intermittent' && rest.occupancy_hours_per_day !== ''
          ? Number(rest.occupancy_hours_per_day)
          : undefined,
      use_category: internalCategory,
      ventilation,
      units
    };
    delete payload.use_category_user;
    onSubmit(payload);
  }

  const lengthUnit = units === 'metric' ? 'm' : 'ft';
  const areaUnit   = units === 'metric' ? 'm²' : 'ft²';
  const floorAreaDisplay = (v.length * v.width).toFixed(1);
  const volumeDisplay    = (v.length * v.width * v.height).toFixed(1);

  return (
    <form className="form" onSubmit={handleSubmit} autoComplete="off">
      <fieldset>
        <legend>1. Space</legend>

        <div className="units-toggle" role="radiogroup" aria-label="Units">
          <label className={units === 'metric' ? 'selected' : ''}>
            <input type="radio" name="units" value="metric"
                   checked={units === 'metric'}
                   onChange={() => setUnits('metric')} />
            Metric (m, m²)
          </label>
          <label className={units === 'imperial' ? 'selected' : ''}>
            <input type="radio" name="units" value="imperial"
                   checked={units === 'imperial'}
                   onChange={() => setUnits('imperial')} />
            Imperial (ft, ft²)
          </label>
        </div>

        <div className="dim-grid">
          <label>Length ({lengthUnit})
            <input type="number" min="0" step="0.1"
                   value={v.length} onChange={numDim('length')} required />
          </label>
          <label>Width ({lengthUnit})
            <input type="number" min="0" step="0.1"
                   value={v.width} onChange={numDim('width')} required />
          </label>
          <label>Height ({lengthUnit})
            <input type="number" min="0" step="0.1"
                   value={v.height} onChange={numDim('height')} required />
          </label>
        </div>

        <p className="derived">
          Floor area = <strong>{floorAreaDisplay} {areaUnit}</strong>
          {' · '}
          Volume = <strong>{volumeDisplay} {units === 'metric' ? 'm³' : 'ft³'}</strong>
          {' '}
          <small>(derived; converted to metric before submission)</small>
        </p>
      </fieldset>

      <fieldset>
        <legend>2. Existing ventilation</legend>

        <div className="units-toggle" role="radiogroup" aria-label="Ventilation input mode">
          {VENT_MODES.map(([k, label]) => (
            <label key={k} className={ventMode === k ? 'selected' : ''}>
              <input type="radio" name="vent_mode" value={k}
                     checked={ventMode === k}
                     onChange={() => setVentMode(k)} />
              {label}
            </label>
          ))}
        </div>

        {ventMode === 'ach' && (
          <div className="ach-row">
            <label>Outdoor air ACH
              <input type="number" min="0" step="0.1"
                     value={ventAch}
                     onChange={(e) => setVentAch(e.target.value)} required />
            </label>
            <label>Recirculation ACH
              <input type="number" min="0" step="0.5"
                     value={ventRecircAch}
                     onChange={(e) => setVentRecircAch(e.target.value)} />
              <small>Set 0 for DOAS / ERV / HRV (no recirculation).</small>
            </label>
          </div>
        )}

        {ventMode === 'unit' && (
          <div className="ach-row">
            <label>Unit model
              <select value={ventUnitId}
                      onChange={(e) => setVentUnitId(e.target.value)}
                      required>
                <option value="">— select —</option>
                {ventilationUnits.map(u => (
                  <option key={u.id} value={u.id}>
                    {u.manufacturer} — {u.model} ({u.type.toUpperCase()})
                  </option>
                ))}
              </select>
            </label>
            <label>Unit count
              <input type="number" min="1" step="1"
                     value={ventUnitCount}
                     onChange={(e) => setVentUnitCount(e.target.value)} />
            </label>
            <label>Recirculation ACH override (optional)
              <input type="number" min="0" step="0.5"
                     value={ventRecircAch}
                     onChange={(e) => setVentRecircAch(e.target.value)} />
              <small>Leave blank to auto-derive from the unit's OA fraction
              (ERV/HRV/DOAS default to 0).</small>
            </label>
          </div>
        )}

        {ventMode === 'airflow' && (
          <div className="ach-row">
            <label>Supply airflow
              <input type="number" min="0" step="50"
                     value={ventAirflow}
                     onChange={(e) => setVentAirflow(e.target.value)}
                     required />
            </label>
            <label>Unit
              <select value={ventAirflowUnit}
                      onChange={(e) => setVentAirflowUnit(e.target.value)}>
                <option value="m3_per_h">m³/h</option>
                <option value="cfm">CFM (ft³/min)</option>
              </select>
            </label>
            <label>Recirculation ACH override (optional)
              <input type="number" min="0" step="0.5"
                     value={ventRecircAch}
                     onChange={(e) => setVentRecircAch(e.target.value)} />
              <small>Leave blank to assume 0 (treat as 100% OA).</small>
            </label>
          </div>
        )}

        {ventilationPreview && (
          <p className="derived">
            <strong>Derived:</strong> OA ACH = <strong>{ventilationPreview.ach_oa.toFixed(2)}</strong>
            {' · '}
            Recirc ACH = <strong>{ventilationPreview.ach_recirc.toFixed(2)}</strong>
            {ventilationPreview.source === 'unit' && ventilationPreview.unit && (
              <> · {ventilationPreview.unit.manufacturer} {ventilationPreview.unit.model}</>
            )}
            {ventilationPreview.source === 'airflow' && ventilationPreview.airflow && (
              <> · {ventilationPreview.airflow.value.toFixed(0)} {ventilationPreview.airflow.unit.toUpperCase()}
              {' = '}{ventilationPreview.airflow.m3h.toFixed(0)} m³/h</>
            )}
            {ventilationPreview.error && <em> ({ventilationPreview.error})</em>}
          </p>
        )}
      </fieldset>

      <fieldset>
        <legend>3. Occupancy and use</legend>
        <label>Number of people
          <input type="number" min="0" step="1" value={rest.occupants} onChange={num('occupants')} required />
          <small>Average occupancy. Use 0 if unoccupied.</small>
        </label>
        <label>Occupancy pattern
          <select value={rest.occupancy_pattern}
                  onChange={e => update('occupancy_pattern', e.target.value)}>
            {OCCUPANCY_PATTERNS.map(([k, label]) =>
              <option key={k} value={k}>{label}</option>)}
          </select>
        </label>
        {rest.occupancy_pattern === 'intermittent' && (
          <label>Hours of occupancy per day
            <input type="number" min="0" max="24" step="0.5"
                   value={rest.occupancy_hours_per_day}
                   onChange={num('occupancy_hours_per_day')}
                   required />
            <small>How many hours per day is the room actually occupied?
            The TLV check scales by this fraction (occupancy_hours / 24).</small>
          </label>
        )}
        <label>Exposure duration per person (hours/day)
          <input type="number" min="0" step="0.5" value={rest.exposure_hours} onChange={num('exposure_hours')} required />
          <small>Used for far-UVC and upper-room TLV checks. Equal to
          hours of occupancy for continuous, or the same value for
          intermittent.</small>
        </label>
        <label>Use case
          <select value={rest.use_category_user}
                  onChange={e => update('use_category_user', e.target.value)}>
            {USE_CATEGORIES.map(([k, label]) =>
              <option key={k} value={k}>{label}</option>)}
          </select>
        </label>
      </fieldset>

      <fieldset>
        <legend>4. Pathogen target</legend>
        <label>Primary target
          <select value={rest.pathogen} onChange={e => update('pathogen', e.target.value)}>
            {PATHOGENS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
          </select>
        </label>
        <label>Target log reduction per hour
          <input type="number" min="0.1" step="0.1" value={rest.target_log} onChange={num('target_log')} required />
          <small>1 log = 90% inactivation, 2 log = 99%, 3 log = 99.9%.</small>
        </label>
        <label>Aerosol or surface?
          <select value={rest.mode} onChange={e => update('mode', e.target.value)}>
            <option value="aerosol">Aerosol (airborne)</option>
            <option value="surface">Surface (not modeled — see note)</option>
          </select>
          <small>Surface dosing requires direct line-of-sight; this MVP targets air disinfection.</small>
        </label>
      </fieldset>

      <fieldset>
        <legend>5. Technology preference (optional)</legend>
        <label>Technology to evaluate
          <select value={rest.tech} onChange={e => update('tech', e.target.value)}>
            <option value="auto">Auto — let the engine recommend</option>
            <option value="far_uvc_222">Far-UVC 222 nm (occupied room)</option>
            <option value="upper_room_254">Upper-room GUV 254 nm (occupied lower room)</option>
            <option value="in_duct_254">In-duct GUV 254 nm (HVAC airstream)</option>
          </select>
        </label>
        <label>Reflectivity of upper walls (for upper-room GUV only)
          <select value={rest.reflectivity} onChange={e => update('reflectivity', e.target.value)}>
            <option value="low">Low (acoustic tile, fabric) — typical</option>
            <option value="med">Medium (painted gypsum)</option>
            <option value="high">High (aluminum, gloss) — boost assumed</option>
          </select>
        </label>
      </fieldset>

      <fieldset>
        <legend>6. Cost inputs (optional)</legend>
        <label>Electricity cost (USD/kWh)
          <input type="number" min="0" step="0.01" value={rest.elec_cost} onChange={num('elec_cost')} required />
        </label>
        <label>Operating hours per year
          <input type="number" min="0" step="100" value={rest.op_hours} onChange={num('op_hours')} required />
        </label>
      </fieldset>

      <button type="submit" className="btn-primary" disabled={busy}>
        {busy ? 'Calculating…' : 'Generate recommendation'}
      </button>
      {error && <p className="form-error">Error: {error}</p>}
    </form>
  );
}

function roundTo(x, n) {
  const p = Math.pow(10, n);
  return Math.round(x * p) / p;
}
