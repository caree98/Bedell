// Small in-app lamp catalog. uvOutput is the germicidal (254 nm) power in watts
// delivered to the room (after ballast/lamp losses). priceUsd is for cost estimate.
export const LAMPS = [
  {
    id: "lpl-15w",
    name: "LPL 15 W T8 germicidal",
    wattage: 15,
    uvOutputW: 4.9,
    lengthMm: 450,
    fixtureType: "upper-air",
    priceUsd: 65,
    notes: "Common 15 W fixture, 4.9 W UV-C @ 254 nm."
  },
  {
    id: "lpl-30w",
    name: "LPL 30 W T8 germicidal",
    wattage: 30,
    uvOutputW: 10.0,
    lengthMm: 900,
    fixtureType: "upper-air",
    priceUsd: 95,
    notes: "Standard 30 W upper-air unit, ~10 W UV-C."
  },
  {
    id: "philips-tuv-36w",
    name: "Philips TUV 36 W PL-L",
    wattage: 36,
    uvOutputW: 12.0,
    lengthMm: 415,
    fixtureType: "in-room",
    priceUsd: 120,
    notes: "Compact PL-L, often used in upper-air wall units."
  },
  {
    id: "philips-tuv-75w",
    name: "Philips TUV 75 W HO",
    wattage: 75,
    uvOutputW: 25.5,
    lengthMm: 530,
    fixtureType: "upper-air",
    priceUsd: 210,
    notes: "High-output 75 W unit, common in healthcare upper-air."
  },
  {
    id: "atlantic-uv-150w",
    name: "Atlantic Ultraviolet 150 W",
    wattage: 150,
    uvOutputW: 47.0,
    lengthMm: 1100,
    fixtureType: "in-room",
    priceUsd: 540,
    notes: "High-power in-room unit. Use with care; safety required."
  }
];

export function getLamp(id) {
  return LAMPS.find(l => l.id === id);
}
