// Web-crawl fallback: when a lamp SKU isn't in the local catalog, try to
// fetch its spec sheet from a manufacturer page and extract UV output.
// MVP scope: a single function that takes a URL and returns parsed specs.

import axios from "axios";
import * as cheerio from "cheerio";

export async function lookupLampFromUrl(url) {
  if (!url || typeof url !== "string") {
    throw new Error("lookupLampFromUrl: url required");
  }
  let html;
  try {
    const res = await axios.get(url, {
      timeout: 8000,
      headers: { "User-Agent": "GUV-Recommender/0.1 (+bot)" }
    });
    html = res.data;
  } catch (err) {
    throw new Error(`Fetch failed: ${err.message}`);
  }

  const $ = cheerio.load(html);
  const text = $("body").text().replace(/\s+/g, " ");

  // Heuristic extractors — intentionally simple for MVP.
  const wattage = extractNumber(text, /(\d+(?:\.\d+)?)\s*W/i);
  const uvOutputW = extractNumber(
    text,
    /(UV-?C|254\s*nm)[^0-9]*(\d+(?:\.\d+)?)\s*W/i,
    2
  );
  const priceUsd = extractNumber(text, /\$\s*(\d+(?:\.\d+)?)/);
  const title =
    $("h1").first().text().trim() ||
    $("title").first().text().trim() ||
    "Unknown lamp";

  if (!wattage && !uvOutputW) {
    return { found: false, title, message: "Could not extract specs from page." };
  }
  return {
    found: true,
    title,
    wattage: wattage ?? null,
    uvOutputW: uvOutputW ?? null,
    priceUsd: priceUsd ?? null,
    sourceUrl: url
  };
}

function extractNumber(text, re, group = 1) {
  const m = text.match(re);
  if (!m) return null;
  const v = parseFloat(m[group]);
  return Number.isFinite(v) ? v : null;
}
