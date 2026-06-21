// units.js — client-side unit conversion.  Mirrors backend/app/engine/units.py.

const M_PER_FT = 0.3048;
const FT_PER_M = 1.0 / M_PER_FT;
const FT2_PER_M2 = FT_PER_M * FT_PER_M;
const M2_PER_FT2 = M_PER_FT * M_PER_FT;

export const ftToM   = (x) => x * M_PER_FT;
export const mToFt   = (x) => x * FT_PER_M;
export const ft2ToM2 = (x) => x * M2_PER_FT2;
export const m2ToFt2 = (x) => x * FT2_PER_M2;
export const ft3ToM3 = (x) => x * M_PER_FT * M_PER_FT * M_PER_FT;
export const m3ToFt3 = (x) => x * FT_PER_M * FT_PER_M * FT_PER_M;
