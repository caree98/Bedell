// api.js — client wrapper for the FastAPI backend.

const BASE = '';

async function jsonFetch(path, opts = {}) {
  const r = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  if (!r.ok) {
    let detail;
    try { detail = (await r.json()).detail; }
    catch { detail = await r.text(); }
    throw new Error(typeof detail === 'string' ? detail : 'HTTP ' + r.status);
  }
  return r.json();
}

export async function recommend(input) {
  return jsonFetch('/api/calc/recommend', {
    method: 'POST',
    body: JSON.stringify(input),
  });
}

export async function listFixtures(params) {
  const qs = params ? '?' + new URLSearchParams(params).toString() : '';
  return jsonFetch('/api/fixtures' + qs);
}

export async function getFixture(id) {
  return jsonFetch('/api/fixtures/' + encodeURIComponent(id));
}

export async function listCitations() {
  return jsonFetch('/api/citations');
}

export async function getCitation(id) {
  return jsonFetch('/api/citations/' + encodeURIComponent(id));
}

export async function listVentilationUnits() {
  return jsonFetch('/api/ventilation_units');
}

export async function getVentilationUnit(id) {
  return jsonFetch('/api/ventilation_units/' + encodeURIComponent(id));
}
