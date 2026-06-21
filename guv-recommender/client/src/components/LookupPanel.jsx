import { useState } from "react";

export default function LookupPanel({ onAdd }) {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  async function lookup(e) {
    e.preventDefault();
    setMsg(null);
    setBusy(true);
    try {
      const res = await fetch("/api/lookup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Lookup failed");
      if (!data.found) {
        setMsg("Page fetched, but no UV spec recognized.");
      } else {
        setMsg(`Found: ${data.title} — ${data.wattage ?? "?"} W, `
             + `${data.uvOutputW ?? "?"} W UV-C.`);
        onAdd({
          id: `crawled-${Date.now()}`,
          name: data.title,
          wattage: data.wattage ?? 0,
          uvOutputW: data.uvOutputW ?? 0,
          lengthMm: 0,
          fixtureType: "upper-air",
          priceUsd: data.priceUsd ?? 0,
          notes: `From ${data.sourceUrl}`
        });
      }
    } catch (err) {
      setMsg(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ marginTop: 20, paddingTop: 14, borderTop: "1px solid #262b39" }}>
      <label>Lamp lookup (URL fallback)</label>
      <form className="lookup" onSubmit={lookup}>
        <input type="url" value={url} onChange={e => setUrl(e.target.value)}
               placeholder="https://manufacturer.com/lamp-spec-page" />
        <button className="secondary" type="submit" disabled={busy || !url}>
          {busy ? "…" : "Fetch"}
        </button>
      </form>
      {msg && <div style={{ fontSize: 12, marginTop: 6, color: "#8a93a6" }}>{msg}</div>}
    </div>
  );
}
