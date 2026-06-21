import express from "express";
import cors from "cors";
import { recommend, LAMPS, PATHOGENS } from "./calc.js";
import { lookupLampFromUrl } from "./crawl.js";

const app = express();
app.use(cors());
app.use(express.json());

app.get("/api/health", (_req, res) => res.json({ ok: true }));

app.get("/api/catalog", (_req, res) => {
  res.json({ lamps: LAMPS, pathogens: PATHOGENS });
});

app.post("/api/recommend", (req, res) => {
  try {
    const { room, target, lamp, options } = req.body || {};
    if (!room || !target || !lamp) {
      return res.status(400).json({ error: "room, target, lamp are required" });
    }
    const result = recommend({ room, target, lamp, options: options || {} });
    res.json(result);
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
});

// Crawl fallback: caller supplies a manufacturer URL; we try to extract
// a lamp spec. Intentionally a separate endpoint so the calc engine
// never blocks on the network.
app.post("/api/lookup", async (req, res) => {
  try {
    const { url } = req.body || {};
    const result = await lookupLampFromUrl(url);
    res.json(result);
  } catch (err) {
    res.status(400).json({ error: err.message });
  }
});

const PORT = process.env.PORT || 5174;
app.listen(PORT, () => {
  console.log(`GUV recommender API on http://localhost:${PORT}`);
});
