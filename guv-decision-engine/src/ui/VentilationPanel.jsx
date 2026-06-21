import { useState } from 'react';
import { getVentilationUnit } from './api.js';

const TYPE_LABEL = {
  ahu:     'AHU (air handling unit)',
  erv:     'ERV (energy recovery ventilator)',
  hrv:     'HRV (heat recovery ventilator)',
  doas:    'DOAS (dedicated outdoor air system)',
  rooftop: 'Rooftop unit'
};

export default function VentilationPanel({ units }) {
  const [open, setOpen] = useState(null);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(false);

  async function pick(id) {
    setOpen(id);
    setDetail(null);
    setLoading(true);
    try { setDetail(await getVentilationUnit(id)); }
    catch (e) { setDetail({ error: e.message }); }
    finally { setLoading(false); }
  }

  if (!units || units.length === 0) {
    return (
      <section className="catalog">
        <h2>Ventilation unit catalog</h2>
        <p>Catalog unavailable. (Is the backend running?)</p>
      </section>
    );
  }

  return (
    <section className="catalog">
      <h2>Ventilation unit catalog</h2>
      <p className="catalog-disclaimer">
        Planning airflow values from manufacturer spec sheets. Final sizing
        requires field measurement of the installed unit.
      </p>
      <ul className="fixture-list">
        {units.map(u => (
          <li key={u.id} className={open === u.id ? 'selected' : ''}>
            <button className="fixture-btn" onClick={() => pick(u.id)}>
              <strong>{u.manufacturer}</strong> — {u.model}
              <br />
              <small>
                {TYPE_LABEL[u.type] || u.type}
                {u.supply_airflow_m3_per_h != null &&
                  ` · ${u.supply_airflow_m3_per_h.toLocaleString()} m³/h supply`}
                {u.outdoor_air_fraction != null &&
                  ` · ${(u.outdoor_air_fraction * 100).toFixed(0)}% OA`}
              </small>
            </button>
          </li>
        ))}
      </ul>

      {open && (
        <div className="fixture-detail">
          <h3>Selected: {open}</h3>
          {loading && <p>Loading…</p>}
          {detail && !loading && detail.error && <p className="form-error">{detail.error}</p>}
          {detail && !loading && !detail.error && (
            <>
              <table className="report-table">
                <tbody>
                  {Object.entries(detail).map(([k, v]) => (
                    <tr key={k}><th>{k}</th><td className="num">{String(v)}</td></tr>
                  ))}
                </tbody>
              </table>
              {detail.efficiency_notes && (
                <p className="source-line"><strong>Notes:</strong> {detail.efficiency_notes}</p>
              )}
              {detail.source && (
                <p className="source-line">Source: {detail.source}</p>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}
