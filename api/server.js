/**
 * Competitor Analysis API — Express server
 * Bridges the frontend with the Python NLP/scraper backend.
 *
 * Endpoints:
 *   POST /api/keywords      { topic }
 *   POST /api/intent        { query }
 *   POST /api/competitors   { niche }
 *   POST /api/gaps          { niche }
 *   POST /api/scrape        { url }
 */

const express    = require("express");
const cors       = require("cors");
const { spawn }  = require("child_process");
const path       = require("path");

const app  = express();
const PORT = process.env.PORT || 3000;

// ── Middleware ────────────────────────────────────────────────────────────────
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, "../frontend")));

// ── Python bridge ─────────────────────────────────────────────────────────────
function runPython(script, args) {
  return new Promise((resolve, reject) => {
    const scriptPath = path.join(__dirname, "../backend", script);
    const proc = spawn("python", [scriptPath, ...args]);

    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (d) => (stdout += d.toString()));
    proc.stderr.on("data", (d) => (stderr += d.toString()));

    proc.on("close", (code) => {
      if (code !== 0) {
        reject(new Error(stderr || `Python exited with code ${code}`));
        return;
      }
      try {
        resolve(JSON.parse(stdout));
      } catch (e) {
        reject(new Error(`Failed to parse Python output: ${stdout}`));
      }
    });

    proc.on("error", reject);
  });
}

// ── Helper: validate required body fields ────────────────────────────────────
function requireFields(fields, body, res) {
  for (const f of fields) {
    if (!body[f] || !String(body[f]).trim()) {
      res.status(400).json({ error: `Missing required field: ${f}` });
      return false;
    }
  }
  return true;
}

// ── Routes ────────────────────────────────────────────────────────────────────

// Keyword research
app.post("/api/keywords", async (req, res) => {
  if (!requireFields(["topic"], req.body, res)) return;
  try {
    const data = await runPython("nlp/analyzer.py", ["keywords", req.body.topic]);
    res.json(data);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Intent classification
app.post("/api/intent", async (req, res) => {
  if (!requireFields(["query"], req.body, res)) return;
  try {
    const data = await runPython("nlp/analyzer.py", ["intent", req.body.query]);
    res.json(data);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Competitor comparison
app.post("/api/competitors", async (req, res) => {
  if (!requireFields(["niche"], req.body, res)) return;
  try {
    const data = await runPython("nlp/analyzer.py", ["competitors", req.body.niche]);
    res.json(data);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Keyword gap finder
app.post("/api/gaps", async (req, res) => {
  if (!requireFields(["niche"], req.body, res)) return;
  try {
    const data = await runPython("nlp/analyzer.py", ["gaps", req.body.niche]);
    res.json(data);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// URL scraper + SEO analysis
app.post("/api/scrape", async (req, res) => {
  if (!requireFields(["url"], req.body, res)) return;

  // Basic URL validation
  try { new URL(req.body.url); } catch {
    return res.status(400).json({ error: "Invalid URL format" });
  }

  try {
    const data = await runPython("scrapers/scraper.py", [req.body.url]);
    res.json(Array.isArray(data) ? data[0] : data);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Health check
app.get("/api/health", (_req, res) => {
  res.json({ status: "ok", version: "1.0.0" });
});

// Serve frontend for any unmatched route
app.get("*", (_req, res) => {
  res.sendFile(path.join(__dirname, "../frontend/index.html"));
});

// ── Start ─────────────────────────────────────────────────────────────────────
app.listen(PORT, () => {
  console.log(`\n🚀  Competitor Analyzer API running at http://localhost:${PORT}`);
  console.log(`   Frontend   → http://localhost:${PORT}`);
  console.log(`   Health     → http://localhost:${PORT}/api/health\n`);
});

module.exports = app;
