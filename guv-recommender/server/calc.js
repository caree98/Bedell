// Dose-based GUV recommendation engine using the equivalent-ACH model
// from CDC / NIOSH upper-air GUV guidance.
//
// Core model (well-mixed room, upper-air GUV):
//
//   eACH_UV = (P_UVC × f) / V        (equivalent air changes per hour)
//
// where
//   P_UVC  = germicidal power in the upper zone (W)
//   f      = fixture geometry factor (1/m), empirical; ~30 for typical
//            upper-air wall units, ~20 for ceiling louvered units
//   V      = room volume (m³)
//
// By convention, 1 eACH_UV ≈ 1 log of inactivation per hour of continuous
// operation for a well-mixed room, so:
//
//   log_reduction_achieved_per_hour ≈ eACH_UV
//
// We invert this to size the system:
//
//   P_UVC_required = (log_red / t_continuous_h) × V / f
//
// and pick the smallest integer fixture count that meets or exceeds that.

import { LAMPS, getLamp } from "./catalog.js";
import { PATHOGENS, doseForLogReduction } from "./pathogens.js";

const DEFAULTS = {
  reflectance: 0.3,
  humidity: 0.5,
  fixtureCoupling: 0.7,
  fUpperAir: 30,
  fInRoom: 18,
  safetyMargin: 1.5,
  continuousHours: 1,
  maxOccupantExposure: 0.2
};

function effectiveEfficiency(input) {
  const r = clamp(input.reflectance ?? DEFAULTS.reflectance, 0, 0.9);
  const h = clamp(input.humidity ?? DEFAULTS.humidity, 0, 1);
  const c = clamp(input.fixtureCoupling ?? DEFAULTS.fixtureCoupling, 0.1, 1);
  const humidityFactor = 1 - 0.3 * h;
  const reflectanceFactor = 0.85 + 0.3 * r;
  return c * humidityFactor * reflectanceFactor;
}

function clamp(x, lo, hi) { return Math.min(hi, Math.max(lo, x)); }

function recommend({ room, target, lamp, options = {} }) {
  const pathogen = PATHOGENS.find(p => p.id === target.pathogenId);
  if (!pathogen) throw new Error(`Unknown pathogen: ${target.pathogenId}`);
  const lampDef = getLamp(lamp.id);
  if (!lampDef) throw new Error(`Unknown lamp: ${lamp.id}`);

  const V = room.length * room.width * room.height;
  if (V <= 0) throw new Error("Room dimensions must be positive.");

  const eta = effectiveEfficiency(options);
  const f = lampDef.fixtureType === "upper-air"
    ? (options.fUpperAir ?? DEFAULTS.fUpperAir)
    : (options.fInRoom ?? DEFAULTS.fInRoom);
  const margin = options.safetyMargin ?? DEFAULTS.safetyMargin;
  const tHours = options.continuousHours ?? DEFAULTS.continuousHours;

  const eACH_required = target.logReduction / tHours;
  const P_required_uvc = (eACH_required * V) / (f * eta);
  const P_with_margin = P_required_uvc * margin;

  const nExact = P_with_margin / lampDef.uvOutputW;
  const nLamps = Math.max(1, Math.ceil(nExact));

  const P_total = nLamps * lampDef.uvOutputW;
  const eACH_achieved = (P_total * f * eta) / V;
  const logRedAchieved = eACH_achieved * tHours;

  const D_1 = pathogen.d1_mJ_cm2;
  const requiredDose_mJ_cm2 = D_1 * target.logReduction;

  const intensityAt1m = (lampDef.uvOutputW * 0.1) / (4 * Math.PI * 1);
  const safetyFlag = lampDef.fixtureType === "in-room" ||
                     intensityAt1m > DEFAULTS.maxOccupantExposure;

  const placement = placeFixtures(nLamps, room, lampDef);

  return {
    inputs: { room, target, lamp: lampDef, options },
    volume_m3: round(V, 2),
    pathogen: pathogen.name,
    logReduction_target: target.logReduction,
    logReduction_achieved: round(logRedAchieved, 2),
    eACH_required: round(eACH_required, 2),
    eACH_achieved: round(eACH_achieved, 2),
    requiredDose_mJ_cm2: round(requiredDose_mJ_cm2, 2),
    d1_mJ_cm2: D_1,
    efficiency: round(eta, 3),
    fixtureFactor: f,
    requiredPower_W: round(P_with_margin, 2),
    totalInstalledPower_W: round(P_total, 2),
    nLamps,
    placement,
    safety: {
      flag: safetyFlag,
      intensityAt1m_W_m2: round(intensityAt1m, 3),
      reason: safetyFlag
        ? (lampDef.fixtureType === "in-room"
            ? "In-room fixture type selected: direct occupant UV-C exposure possible. Use upper-air mounting or shielding."
            : `Estimated 1 m intensity ${round(intensityAt1m,3)} W/m² exceeds 0.2 W/m² threshold. Use upper-air mounting or shielding.`)
        : "Configuration OK. Use upper-air mounting to keep fixtures above occupant head height."
    },
    cost: {
      unitPriceUsd: lampDef.priceUsd,
      totalUsd: lampDef.priceUsd * nLamps
    }
  };
}

function placeFixtures(n, room, lamp) {
  let cols = Math.ceil(Math.sqrt(n));
  let rows = Math.ceil(n / cols);
  const points = [];
  const xStep = room.length / (cols + 1);
  const yStep = room.width  / (rows + 1);
  for (let r = 1; r <= rows && points.length < n; r++) {
    for (let c = 1; c <= cols && points.length < n; c++) {
      points.push({
        x_m: round(c * xStep, 2),
        y_m: round(r * yStep, 2),
        height_m: room.height,
        orientation: lamp.fixtureType === "upper-air" ? "down" : "horizontal"
      });
    }
  }
  return { rows, cols, points };
}

function round(x, d=2) { const m = 10**d; return Math.round(x*m)/m; }

export { recommend, LAMPS, PATHOGENS };
