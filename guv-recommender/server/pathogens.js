// UV dose tables (J/m² or mJ/cm²) for a 1-log (90%) reduction at 254 nm.
// Source: Kowalski (2009) and IES / CIE published values, rounded for an MVP.
// Dose scales linearly with log reduction: D_n = D_1 * n.
export const PATHOGENS = [
  { id: "sars-cov-2",   name: "SARS-CoV-2 (aerosol)",  d1_mJ_cm2: 3.0,  group: "Virus (enveloped)" },
  { id: "influenza",    name: "Influenza A",           d1_mJ_cm2: 4.5,  group: "Virus (enveloped)" },
  { id: "mrsa",         name: "MRSA",                  d1_mJ_cm2: 6.6,  group: "Bacteria" },
  { id: "ecoli",        name: "E. coli",               d1_mJ_cm2: 6.6,  group: "Bacteria" },
  { id: "tb",           name: "M. tuberculosis",       d1_mJ_cm2: 10.0, group: "Bacteria" },
  { id: "spores",       name: "B. subtilis spores",    d1_mJ_cm2: 60.0, group: "Spores" },
  { id: "c-diff",       name: "C. difficile spores",   d1_mJ_cm2: 50.0, group: "Spores" },
  { id: "fungi",        name: "Aspergillus (fungi)",   d1_mJ_cm2: 35.0, group: "Fungi" }
];

export function doseForLogReduction(p, logRed) {
  return p.d1_mJ_cm2 * logRed; // mJ/cm²
}
