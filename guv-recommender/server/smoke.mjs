// Quick smoke test of the calc engine. Run: node server/smoke.mjs
import { recommend } from "./calc.js";

const cases = [
  {
    name: "Small office, COVID-19, 2-log in 1 h",
    room: { length: 6, width: 4, height: 2.7 },
    target: { pathogenId: "sars-cov-2", logReduction: 2 },
    lamp: { id: "lpl-30w" }
  },
  {
    name: "Hospital room, TB, 3-log in 1 h",
    room: { length: 8, width: 6, height: 3 },
    target: { pathogenId: "tb", logReduction: 3 },
    lamp: { id: "philips-tuv-75w" }
  },
  {
    name: "Lab, C. diff spores, 4-log in 2 h",
    room: { length: 5, width: 4, height: 2.8 },
    target: { pathogenId: "c-diff", logReduction: 4 },
    lamp: { id: "atlantic-uv-150w" },
    options: { continuousHours: 2 }
  },
  {
    name: "Classroom, Influenza, 1-log in 1 h",
    room: { length: 10, width: 7, height: 3 },
    target: { pathogenId: "influenza", logReduction: 1 },
    lamp: { id: "lpl-30w" }
  }
];

for (const c of cases) {
  const r = recommend(c);
  console.log(`\n=== ${c.name} ===`);
  console.log(`  Volume:        ${r.volume_m3} m³`);
  console.log(`  eACH needed:   ${r.eACH_required}/h   (achieved ${r.eACH_achieved}/h)`);
  console.log(`  Log red:       target ${r.logReduction_target}   achieved ${r.logReduction_achieved}`);
  console.log(`  Power needed:  ${r.requiredPower_W} W`);
  console.log(`  Installed:     ${r.totalInstalledPower_W} W`);
  console.log(`  Fixtures:      ${r.nLamps}`);
  console.log(`  Cost:          $${r.cost.totalUsd}`);
  console.log(`  Safety:        ${r.safety.flag ? "⚠ " : "✓ "}${r.safety.reason}`);
}
