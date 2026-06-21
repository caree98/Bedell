import './Report.css';

const TECH_LABEL = {
  far_uvc_222:    'Far-UVC 222 nm (ceiling, occupied room)',
  upper_room_254: 'Upper-room GUV 254 nm',
  in_duct_254:    'In-duct GUV 254 nm (HVAC airstream)'
};

const CLASS_LABEL = {
  recommend:   'Recommended',
  conditional: 'Conditionally recommended — see caveats',
  avoid:       'Not recommended as configured'
};

function fmt(n, d = 2) {
  if (!isFinite(n) || n == null) return '—';
  const r = Math.round(n * 10 ** d) / 10 ** d;
  if (Math.abs(r) >= 1000) return r.toLocaleString();
  return String(r);
}

function ReportTable({ rows }) {
  return (
    <table className="report-table">
      <tbody>
        {rows.map(([k, v], i) => (
          <tr key={i}><th>{k}</th><td className="num">{v}</td></tr>
        ))}
      </tbody>
    </table>
  );
}

function Recommendation({ decision }) {
  return (
    <div className={`decision ${decision.class}`}>
      Recommendation: {CLASS_LABEL[decision.class] || decision.class}
      {' — '}
      {TECH_LABEL[decision.technology] || decision.technology}
      {decision.reasons && decision.reasons.length > 0 && (
        <ul className="reasons">
          {decision.reasons.map((r, i) => <li key={i}>{r}</li>)}
        </ul>
      )}
    </div>
  );
}

function Sizing({ decision, analysis, input }) {
  // Derived context that always shows regardless of technology.
  // Surfaces the previously-orphan fields so the report matches
  // what the user entered.
  const airTreatedPerYear_m3 = (input.volume_m3 || 0) * (input.op_hours || 0);
  const equivalentACH_total =
    (analysis.ach_uv_delivered || 0) + (input.ach_oa || 0);
  const occupantDensity =
    input.area_m2 > 0 ? (input.occupants / input.area_m2) * 100 : 0;

  if (decision.technology === 'far_uvc_222') {
    return (
      <ReportTable rows={[
        ['Pathogen',                                       input.pathogen],
        ['Target log reduction per hour',                  fmt(input.target_log, 1)],
        ['Dose required (J/m²)',                           fmt(analysis.dose_required_Jm2, 1)],
        ['Dose required (mJ/cm²)',                         fmt(analysis.dose_required_mJcm2, 2)],
        ['Breathing-zone irradiance per fixture (mW/cm²)', fmt(analysis.irradiance_mWcm2, 4)],
        ['Equivalent ACH added by UV alone',               fmt(analysis.ach_uv_per_fixture, 2)],
        ['Equivalent ACH required to hit target',          fmt(analysis.ach_uv_required, 1)],
        ['Equivalent ACH delivered (with N fixtures)',     fmt(analysis.ach_uv_delivered, 2)],
        ['Log reduction per hour (UV only)',               fmt(analysis.log_per_hour_uv_only, 2)],
        ['Fixtures required (planning, 1 per 12 m²)',      String(analysis.fixtures)],
        ['Estimated 8-h eye dose (mJ/cm²)',                fmt(analysis.eye_dose_8h_mJcm2, 3)],
        ['ICNIRP 8-h eye TLV (mJ/cm²)',                    fmt(analysis.eye_TLV_8h_mJcm2, 2)],
        ['TLV margin (×)',                                 fmt(analysis.tlv_margin, 1)]
      ]} />
    );
  }
  if (decision.technology === 'upper_room_254') {
    return (
      <ReportTable rows={[
        ['Pathogen',                                       input.pathogen],
        ['Reflection factor applied',                      fmt(analysis.reflection_factor, 2)],
        ['Average upper-zone irradiance (mW/cm²)',         fmt(analysis.upper_irradiance_mWcm2, 4)],
        ['Mixing factor (NIOSH 2009 planning)',            '0.20'],
        ['Equivalent ACH added per fixture (UV only)',     fmt(analysis.ach_uv_per_fixture, 2)],
        ['Equivalent ACH delivered (with N fixtures)',     fmt(analysis.ach_uv_delivered, 2)],
        ['Log reduction per hour (UV only)',               fmt(analysis.log_per_hour_uv_only, 2)],
        ['Fixtures required (planning, 1 per 22 m²)',      String(analysis.fixtures)],
        ['Lower-room irradiance assumed (mW/cm²)',         fmt(analysis.lower_irradiance_mWcm2, 5)],
        ['Estimated 8-h lower-room eye dose (mJ/cm²)',     fmt(analysis.eye_dose_lower_8h_mJcm2, 3)],
        ['ACGIH 8-h eye TLV (mJ/cm²)',                     fmt(analysis.eye_TLV_8h_mJcm2, 2)]
      ]} />
    );
  }
  if (decision.technology === 'in_duct_254') {
    return (
      <ReportTable rows={[
        ['Pathogen',                                       input.pathogen],
        ['Recirculation ACH (input)',                      fmt(input.ach_recirc, 1)],
        ['Residence time in UV section (s, assumed)',      fmt(analysis.t_res_s, 1)],
        ['Dose per pass (J/m², screening)',                fmt(analysis.D_pass_Jm2, 2)],
        ['Log reduction per pass (capped at 6)',           fmt(analysis.log_per_pass, 3)],
        ['Fractional kill per pass',                       fmt(analysis.frac_per_pass, 4)],
        ['Passes per hour (recirculation)',                fmt(analysis.passes_per_hour, 1)],
        ['Equivalent ACH added (UV only)',                 fmt(analysis.ach_uv_delivered, 2)],
        ['Log reduction per hour (UV only)',               fmt(analysis.log_per_hour_uv_only, 2)],
        ['Fixtures assumed (AHU install)',                 String(analysis.fixtures)]
      ]} />
    );
  }
  return null;
}

function Cost({ analysis, input }) {
  const cost = (analysis.energy_kWh || 0) * (input.elec_cost || 0);
  return (
    <ReportTable rows={[
      ['Annual energy use (kWh)',         fmt(analysis.energy_kWh, 1)],
      ['Electricity cost (USD/kWh)',      fmt(input.elec_cost, 2)],
      ['Annual electricity cost (USD)',   fmt(cost, 2)],
      ['Note', 'Lamp electrical input only. Excludes fixture, install, and lamp-replacement cost. Excludes any HVAC energy offset.']
    ]} />
  );
}

function Caveats({ decision }) {
  if (!decision.caveats || !decision.caveats.length) return <p>None.</p>;
  return (
    <ul className="caveats">
      {decision.caveats.map((c, i) => <li key={i}>{c}</li>)}
    </ul>
  );
}

function CalcLog({ input, decision, analysis }) {
  const text = [
    'GUV Deployment Decision Engine — calculation log',
    'Generated: ' + new Date().toISOString(),
    'Input: ' + JSON.stringify(input, null, 2),
    'Decision: ' + JSON.stringify(decision, null, 2),
    'Analysis: ' + JSON.stringify(analysis, null, 2)
  ].join('\n');
  return <pre className="calc-log">{text}</pre>;
}

export default function Report({ decision, analysis, input }) {
  return (
    <section className="report">
      <h2>Recommendation</h2>
      <Recommendation decision={decision} />

      <h2>Sizing</h2>
      <h3 className="sizing-sub">Space (input and derived)</h3>
      <ReportTable rows={[
        ['Length (m)',                       fmt(input.length_m, 2)],
        ['Width (m)',                        fmt(input.width_m, 2)],
        ['Ceiling height (m)',               fmt(input.height_m, 2)],
        ['Floor area (m², derived)',         fmt(input.area_m2, 2)],
        ['Volume (m³, derived)',             fmt(input.volume_m3, 1)],
        ['Units',                             String(input.units || 'metric')],
        ['Outdoor air ACH (baseline)',       fmt(input.ach_oa, 2)],
        ['Recirculation ACH',                fmt(input.ach_recirc, 2)],
        ['Air treated per year (m³)',        fmt(airTreatedPerYear_m3, 0)]
      ]} />

      <h3 className="sizing-sub">Ventilation (input and derived)</h3>
      <ReportTable rows={(() => {
        const v = input.ventilation;
        const mode = v?.mode || (input.ach_oa != null ? 'ach' : 'ach');
        const ach_oa = input.ach_oa;
        const ach_recirc = input.ach_recirc;
        const rows = [
          ['Input mode',             mode],
          ['Achieved OA ACH',        fmt(ach_oa, 2)],
          ['Achieved recirculation ACH', fmt(ach_recirc, 2)]
        ];
        if (v?.unit_id)             rows.push(['Unit', v.unit_id]);
        if (v?.unit_count)          rows.push(['Unit count', String(v.unit_count)]);
        if (v?.airflow_m3_per_h)    rows.push(['Airflow (input)', fmt(v.airflow_m3_per_h, 0) + ' m³/h']);
        if (v?.airflow_unit)        rows.push(['Airflow unit', v.airflow_unit]);
        if (v?.ach_oa_override != null)
          rows.push(['User-supplied OA ACH', fmt(v.ach_oa_override, 2)]);
        if (v?.recirculation_ach != null)
          rows.push(['User-supplied recirculation ACH', fmt(v.recirculation_ach, 2)]);
        return rows;
      })()} />

      <h3 className="sizing-sub">Occupancy and use (inputs you provided)</h3>
      <ReportTable rows={[
        ['Number of people',                       String(input.occupants)],
        ['Occupancy pattern',                       String(input.occupancy_pattern)],
        ['Hours of occupancy per day',
          input.occupancy_hours_per_day != null
            ? fmt(input.occupancy_hours_per_day, 1)
            : '— (n/a)'],
        ['Occupancy fraction (derived)',
          input.occupancy_pattern === 'continuous'  ? '1.0'
          : input.occupancy_pattern === 'unoccupied' ? '0.0'
          : fmt((input.occupancy_hours_per_day || 0) / 24, 3)],
        ['Occupied during treatment (derived)',
          (input.occupancy_pattern !== 'unoccupied') ? 'yes' : 'no'],
        ['Exposure hours/day',                      fmt(input.exposure_hours, 1)],
        ['Use category',                            String(input.use_category)]
      ]} />

      <h3 className="sizing-sub">Per-technology calculation</h3>
      <Sizing decision={decision} analysis={analysis} input={input} />

      <h2>Operating cost estimate</h2>
      <Cost analysis={analysis} input={input} />

      <h2>Caveats and contraindications</h2>
      <Caveats decision={decision} />

      <h2>Calculation log (audit trail)</h2>
      <CalcLog input={input} decision={decision} analysis={analysis} />

      <p className="report-footer">
        <strong>Not a substitute for an engineer.</strong> Outputs are
        screening-level estimates. Final designs require measurement,
        photometric testing, and review by a qualified UV/airflow professional.
      </p>
    </section>
  );
}
