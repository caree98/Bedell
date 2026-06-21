import { useEffect, useState } from "react";
import RoomForm from "./components/RoomForm.jsx";
import ResultPanel from "./components/ResultPanel.jsx";
import LookupPanel from "./components/LookupPanel.jsx";

export default function App() {
  const [catalog, setCatalog] = useState({ lamps: [], pathogens: [] });
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch("/api/catalog")
      .then(r => r.json())
      .then(setCatalog)
      .catch(e => setError(e.message));
  }, []);

  async function onCompute(payload) {
    setError(null);
    setLoading(true);
    setResult(null);
    try {
      const res = await fetch("/api/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Request failed");
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <h1>GUV Lamp Recommender</h1>
      <div className="subtitle">
        Dose-based fixture recommendation for upper-air germicidal UV.
      </div>

      <div className="grid">
        <div className="card">
          <RoomForm
            lamps={catalog.lamps}
            pathogens={catalog.pathogens}
            onSubmit={onCompute}
            disabled={loading}
          />
          <LookupPanel
            onAdd={(lamp) => {
              setCatalog(c => ({ ...c, lamps: [...c.lamps, lamp] }));
            }}
          />
        </div>

        <div className="card">
          {error && <div className="error">{error}</div>}
          {loading && <div>Calculating…</div>}
          {result && <ResultPanel result={result} />}
          {!result && !loading && !error && (
            <div style={{ color: "#8a93a6" }}>
              Fill in the form and press <b>Recommend</b>.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
