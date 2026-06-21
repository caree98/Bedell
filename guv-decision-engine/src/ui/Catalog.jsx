import { useState, useEffect } from 'react';
import { listFixtures, getFixture, listCitations, getCitation } from './api.js';

const CATEGORY_LABEL = {
  far_uvc_222:                'Far-UVC 222 nm (occupied room)',
  upper_room_254:             'Upper-room GUV 254 nm',
  in_duct_254:                'In-duct GUV 254 nm',
  pulsed_xenon_unoccupied:    'Pulsed-xenon (unoccupied only)'
};

function formatWavelength(w) {
  if (w == null) return '—';
  if (Array.isArray(w)) return w[0] + '–' + w[1] + ' nm';
  return w + ' nm';
}

export default function Catalog() {
  const [category, setCategory] = useState('');
  const [minLogH, setMinLogH]   = useState('');
  const [fixtures, setFixtures] = useState([]);
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState(null);
  const [open, setOpen]         = useState(null);
  const [detail, setDetail]     = useState(null);
  const [citations, setCitations] = useState([]);

  useEffect(() => {
    listCitations().then(setCitations).catch(() => setCitations([]));
  }, []);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const params = {};
    if (category) params.category = category;
    if (minLogH)  params.min_log_h = Number(minLogH);
    listFixtures(params)
      .then(setFixtures)
      .catch(e => setError(e.message || String(e)))
      .finally(() => setLoading(false));
  }, [category, minLogH]);

  async function openFixture(id) {
    setOpen(id);
    setDetail(null);
    try { setDetail(await getFixture(id)); }
    catch (e) { setDetail({ error: e.message }); }
  }

  return (
    <section className="catalog">
      <h2>Fixture catalog &amp; evidence database</h2>
      <p className="catalog-disclaimer">
        Planning values for screening only. Not a product recommendation.
        Every claim points to a citation; every citation is a real source.
      </p>

      <div className="filters">
        <label>Category
          <select value={category} onChange={e => setCategory(e.target.value)}>
            <option value="">All</option>
            {Object.entries(CATEGORY_LABEL).map(([k, v]) =>
              <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label>Minimum claimed log/h
          <input type="number" min="0" step="0.1"
                 value={minLogH} onChange={e => setMinLogH(e.target.value)} />
        </label>
        <span className="filter-count">
          {loading ? 'Loading…' : `${fixtures.length} fixture(s)`}
        </span>
      </div>
      {error && <p className="form-error">Error: {error}</p>}

      <ul className="fixture-list">
        {fixtures.map(f => (
          <li key={f.id} className={open === f.id ? 'selected' : ''}>
            <button className="fixture-btn" onClick={() => openFixture(f.id)}>
              <strong>{f.manufacturer}</strong> — {f.model}
              <br />
              <small>
                {CATEGORY_LABEL[f.category] || f.category}
                {' · '}{formatWavelength(f.wavelength_nm)}
                {f.claimed_log_reduction_h != null &&
                  ` · ${f.claimed_log_reduction_h} log/h claimed`}
                {f.claimed_log_reduction_pass != null &&
                  ` · ${f.claimed_log_reduction_pass} log/pass`}
              </small>
            </button>
          </li>
        ))}
      </ul>

      {detail && open && (
        <FixtureDetailView detail={detail} citations={citations} />
      )}

      <h3 style={{marginTop:'2rem'}}>Curated citation database</h3>
      <p className="catalog-disclaimer">
        {citations.length} primary sources. Click a title for details and
        reverse-citation lookup.
      </p>
      <ul className="citation-list">
        {citations.map(c => (
          <li key={c.id} className="citation-item">
            <div>
              <strong>{c.title}</strong>
              <br />
              <small>
                {c.authors && c.authors + ' · '}
                {c.venue}{c.year ? ` (${c.year})` : ''}
                {' · '}<span className="citation-type">{c.type}</span>
              </small>
            </div>
            {c.url && (
              <a href={c.url} target="_blank" rel="noreferrer noopener"
                 className="citation-link">link</a>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

function FixtureDetailView({ detail, citations }) {
  if (detail.error) return <p className="form-error">{detail.error}</p>;
  return (
    <div className="fixture-detail">
      <h3>{detail.manufacturer} — {detail.model}</h3>
      <table className="report-table">
        <tbody>
          {Object.entries(detail).filter(([k]) => k !== 'claims' && k !== 'citations').map(([k, v]) => (
            <tr key={k}><th>{k}</th><td className="num">{Array.isArray(v) ? v.join(', ') : String(v)}</td></tr>
          ))}
        </tbody>
      </table>

      <h4>Claims and supporting evidence</h4>
      {detail.claims && detail.claims.length > 0 ? (
        <table className="report-table">
          <thead>
            <tr><th>Metric</th><th>Value</th><th>Conditions</th><th>Citation</th></tr>
          </thead>
          <tbody>
            {detail.claims.map(c => {
              const cit = citations.find(x => x.id === c.citation_id);
              return (
                <tr key={c.id}>
                  <td>{c.metric}</td>
                  <td className="num">{c.value}</td>
                  <td>{c.conditions || '—'}</td>
                  <td>
                    {cit ? <>
                      {cit.authors || cit.title} ({cit.year || '—'})
                      {cit.url && <> · <a href={cit.url} target="_blank" rel="noreferrer noopener">link</a></>}
                    </> : c.citation_id}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ) : <p>No structured claims recorded.</p>}

      <h4>Catalog citations</h4>
      {detail.citations && detail.citations.length > 0 ? (
        <ul className="catalog-citations">
          {detail.citations.map(c => (
            <li key={c.id + '-' + c.role}>
              <span className="citation-role">{c.role}</span>
              {' '}{c.authors || c.title} ({c.year || '—'})
              {c.url && <> · <a href={c.url} target="_blank" rel="noreferrer noopener">link</a></>}
            </li>
          ))}
        </ul>
      ) : <p>None.</p>}
    </div>
  );
}
