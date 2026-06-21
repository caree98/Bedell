import PlacementGrid from "./PlacementGrid.jsx";

export default function ResultPanel({ result }) {
  const r = result;
  return (
    <div>
      <div className="big-label">Recommended fixtures</div>
      <div className="big">{r.nLamps} × {r.lamp.name}</div>

      <div className={`flag ${r.safety.flag ? "" : "ok"}`}>
        {r.safety.flag ? "⚠ Safety: " : "✓ "}
        {r.safety.reason}
      </div>

      <div style={{ marginTop: 16 }} className="kv">
        <div>Room volume</div><div>{r.volume_m3} m³</div>
        <div>Target pathogen</div><div>{r.pathogen}</div>
        <div>Log reduction</div><div>{r.logReduction}</div>
        <div>Required dose</div><div>{r.requiredDose_mJ_cm2} mJ/cm²</div>
        <div>Achieved dose</div><div>{r.achievedDose_mJ_cm2} mJ/cm²</div>
        <div>Combined efficiency η</div><div>{r.efficiency}</div>
        <div>Required UV-C power</div><div>{r.requiredPower_W} W</div>
        <div>Total installed UV-C</div><div>{r.totalInstalledPower_W} W</div>
        <div>Unit price</div><div>${r.cost.unitPriceUsd}</div>
        <div>Estimated cost</div><div>${r.cost.totalUsd}</div>
      </div>

      <div style={{ marginTop: 16 }}>
        <div className="big-label">Suggested ceiling placement</div>
        <PlacementGrid room={r.inputs.room} placement={r.placement} />
      </div>
    </div>
  );
}
