import { useState } from "react";

const DEFAULTS = {
  length: 8, width: 6, height: 3,
  pathogenId: "sars-cov-2",
  logReduction: 2,
  exposureTimeSec: 60,
  lampId: "lpl-30w",
  reflectance: 0.3,
  humidity: 0.5,
  fixtureCoupling: 0.7,
  ach: 3,
  safetyMargin: 1.5
};

export default function RoomForm({ lamps, pathogens, onSubmit, disabled }) {
  const [f, setF] = useState(DEFAULTS);

  function update(k, v) { setF(prev => ({ ...prev, [k]: v })); }

  function handle(e) {
    e.preventDefault();
    onSubmit({
      room: {
        length: +f.length, width: +f.width, height: +f.height
      },
      target: {
        pathogenId: f.pathogenId,
        logReduction: +f.logReduction,
        exposureTimeSec: +f.exposureTimeSec
      },
      lamp: { id: f.lampId },
      options: {
        reflectance: +f.reflectance,
        humidity: +f.humidity,
        fixtureCoupling: +f.fixtureCoupling,
        ach: +f.ach,
        safetyMargin: +f.safetyMargin
      }
    });
  }

  return (
    <form onSubmit={handle}>
      <label>Room dimensions (m)</label>
      <div className="row">
        <input type="number" step="0.1" min="0.1"
               value={f.length} onChange={e => update("length", e.target.value)}
               placeholder="Length" />
        <input type="number" step="0.1" min="0.1"
               value={f.width} onChange={e => update("width", e.target.value)}
               placeholder="Width" />
      </div>
      <input type="number" step="0.1" min="1"
             value={f.height} onChange={e => update("height", e.target.value)}
             placeholder="Ceiling height (m)" />

      <label>Target pathogen</label>
      <select value={f.pathogenId} onChange={e => update("pathogenId", e.target.value)}>
        {pathogens.map(p =>
          <option key={p.id} value={p.id}>{p.name}</option>
        )}
      </select>

      <div className="row">
        <div>
          <label>Log reduction</label>
          <input type="number" step="0.5" min="0.5" max="6"
                 value={f.logReduction}
                 onChange={e => update("logReduction", e.target.value)} />
        </div>
        <div>
          <label>Exposure time (s)</label>
          <input type="number" step="5" min="5"
                 value={f.exposureTimeSec}
                 onChange={e => update("exposureTimeSec", e.target.value)} />
        </div>
      </div>

      <label>Lamp / fixture</label>
      <select value={f.lampId} onChange={e => update("lampId", e.target.value)}>
        {lamps.map(l =>
          <option key={l.id} value={l.id}>
            {l.name} — {l.uvOutputW} W UV-C
          </option>
        )}
      </select>

      <details>
        <summary style={{ marginTop: 14, cursor: "pointer", color: "#8a93a6" }}>
          Advanced
        </summary>
        <div className="row">
          <div>
            <label>Reflectance (0–0.9)</label>
            <input type="number" step="0.05" min="0" max="0.9"
                   value={f.reflectance}
                   onChange={e => update("reflectance", e.target.value)} />
          </div>
          <div>
            <label>Humidity (0–1)</label>
            <input type="number" step="0.05" min="0" max="1"
                   value={f.humidity}
                   onChange={e => update("humidity", e.target.value)} />
          </div>
        </div>
        <div className="row">
          <div>
            <label>Fixture coupling (0.1–1)</label>
            <input type="number" step="0.05" min="0.1" max="1"
                   value={f.fixtureCoupling}
                   onChange={e => update("fixtureCoupling", e.target.value)} />
          </div>
          <div>
            <label>Safety margin</label>
            <input type="number" step="0.1" min="1" max="3"
                   value={f.safetyMargin}
                   onChange={e => update("safetyMargin", e.target.value)} />
          </div>
        </div>
        <label>ACH (air changes / hour)</label>
        <input type="number" step="0.5" min="0.5" max="20"
               value={f.ach}
               onChange={e => update("ach", e.target.value)} />
      </details>

      <button type="submit" disabled={disabled}>Recommend</button>
    </form>
  );
}
