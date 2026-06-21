import { useState, useEffect } from 'react';
import InputForm from './InputForm.jsx';
import Report from './Report.jsx';
import Catalog from './Catalog.jsx';
import { recommend, listVentilationUnits } from './api.js';

const DEFAULT_INPUT = {
  volume_m3: 100, area_m2: 40, height_m: 2.7,
  ach_oa: 2, ach_recirc: 3,
  occupied: 'yes', occupants: 10, exposure_hours: 8,
  use_category: 'office',
  pathogen: 'sars_cov_2', target_log: 1, mode: 'aerosol',
  tech: 'auto', reflectivity: 'med',
  elec_cost: 0.15, op_hours: 3000
};

export default function App() {
  const [input, setInput] = useState(DEFAULT_INPUT);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [apiOk, setApiOk] = useState(null);
  const [ventilationUnits, setVentilationUnits] = useState([]);

  // Probe the API on load.
  useEffect(() => {
    fetch('/api/health')
      .then(r => r.ok ? r.json() : Promise.reject())
      .then(() => setApiOk(true))
      .catch(() => setApiOk(false));
  }, []);

  // Load ventilation unit catalog for the form.
  useEffect(() => {
    listVentilationUnits()
      .then(setVentilationUnits)
      .catch(() => setVentilationUnits([]));
  }, []);

  async function handleSubmit(next) {
    setInput(next);
    setBusy(true);
    setError(null);
    try {
      const data = await recommend(next);
      setResult(data);
    } catch (e) {
      setError(e.message || String(e));
      setResult(null);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <h1>GUV Deployment Decision Engine</h1>
        <p className="subtitle">
          A neutral decision-support tool for germicidal UV (GUV) and far-UVC deployment.
          This tool sells nothing. All recommendations are derived from published constants
          and simple physics. Every assumption is shown; every constant is cited.
        </p>
        {apiOk === false && (
          <p className="warning">
            <strong>Backend not reachable.</strong> The FastAPI server on
            <code> http://localhost:8000 </code> is not responding. Start it with
            <code> uvicorn app.main:app --reload </code> from the <code>backend/</code> directory.
          </p>
        )}
        <p className="warning">
          <strong>Not a substitute for an engineer.</strong> Outputs are screening-level
          estimates. Final designs require measurement, photometric testing, and review by a
          qualified UV/airflow professional.
        </p>
      </header>

      <main className="page-main">
        <InputForm
          initial={input}
          onSubmit={handleSubmit}
          busy={busy}
          error={error}
          ventilationUnits={ventilationUnits}
        />
        {result && (
          <Report
            decision={result.decision}
            analysis={result.analysis}
            input={result.input}
          />
        )}
        <Catalog />
      </main>

      <footer className="page-footer">
        <p>
          This tool is provided as-is, with no warranty. It is an aid to judgment, not a
          substitute for it. Verify all outputs against the cited primary sources and local codes.
        </p>
      </footer>
    </div>
  );
}
