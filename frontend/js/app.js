/* ── Config ──────────────────────────────────────────────────────────────── */
const API_BASE = window.location.origin;   // same-origin when served by Express

/* ── Tab navigation ─────────────────────────────────────────────────────── */
document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`panel-${tab}`).classList.add("active");
  });
});

/* ── Enter key shortcuts ─────────────────────────────────────────────────── */
const enterMap = {
  "kw-input":     () => App.keywords(),
  "intent-input": () => App.intent(),
  "comp-input":   () => App.competitors(),
  "gap-input":    () => App.gaps(),
  "scrape-input": () => App.scrape(),
};
Object.entries(enterMap).forEach(([id, fn]) => {
  document.getElementById(id)?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") fn();
  });
});

/* ── Health check ────────────────────────────────────────────────────────── */
async function checkHealth() {
  const dot  = document.getElementById("status-dot");
  const text = document.getElementById("status-text");
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    if (res.ok) {
      dot.className  = "status-dot online";
      text.textContent = "API online";
    } else { throw new Error(); }
  } catch {
    dot.className  = "status-dot offline";
    text.textContent = "API offline";
  }
}
checkHealth();
setInterval(checkHealth, 30_000);

/* ── Utility helpers ─────────────────────────────────────────────────────── */
function show(id)  { document.getElementById(id).classList.add("visible"); }
function hide(id)  { document.getElementById(id).classList.remove("visible"); }
function setHTML(id, html) { document.getElementById(id).innerHTML = html; }

async function apiFetch(endpoint, body) {
  const res = await fetch(`${API_BASE}/api/${endpoint}`, {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function intentBadge(intent) {
  const map = {
    informational: ["badge-info",  "Informational"],
    navigational:  ["badge-green", "Navigational"],
    transactional: ["badge-amber", "Transactional"],
    commercial:    ["badge-pink",  "Commercial"],
  };
  const [cls, label] = map[intent] || ["badge-info", intent];
  return `<span class="badge ${cls}">${label}</span>`;
}

function diffColor(d) {
  if (d <= 30) return "#3ecf8e";
  if (d <= 55) return "#f6a623";
  return "#e05252";
}

function oppColor(o) {
  if (o >= 75) return "#3ecf8e";
  if (o >= 50) return "#6c8ef7";
  return "#f6a623";
}

function progBar(val, colorFn) {
  const col = colorFn(val);
  return `<div class="prog-wrap">
    <div class="prog-bar"><div class="prog-fill" style="width:${val}%;background:${col}"></div></div>
    <span class="prog-text">${val}</span>
  </div>`;
}

function errorHTML(msg) {
  return `<div class="error-box">⚠ ${msg}</div>`;
}

/* ── App actions ─────────────────────────────────────────────────────────── */
const App = {

  /* ── Keyword Research ───────────────────────────────────────────────── */
  async keywords() {
    const topic = document.getElementById("kw-input").value.trim();
    if (!topic) return;
    show("kw-loader"); setHTML("kw-result", "");
    try {
      const data = await apiFetch("keywords", { topic });
      const m    = data.metrics;
      let html   = `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-card__label">Total keywords</div><div class="metric-card__value">${m.total_keywords}</div><div class="metric-card__sub">found for topic</div></div>
          <div class="metric-card"><div class="metric-card__label">Avg difficulty</div><div class="metric-card__value">${m.avg_difficulty}</div><div class="metric-card__sub">out of 100</div></div>
          <div class="metric-card"><div class="metric-card__label">High opportunity</div><div class="metric-card__value">${m.high_opportunity}</div><div class="metric-card__sub">easy wins</div></div>
          <div class="metric-card"><div class="metric-card__label">Avg volume</div><div class="metric-card__value">${m.avg_volume}</div><div class="metric-card__sub">searches / mo</div></div>
        </div>
        <div class="section-label">Keyword opportunities</div>
        <table class="data-table">
          <thead><tr>
            <th>Keyword</th><th>Volume</th><th>Difficulty</th><th>Intent</th><th>Opportunity</th>
          </tr></thead><tbody>`;

      data.keywords.forEach((k) => {
        html += `<tr>
          <td style="font-weight:500">${k.keyword}</td>
          <td style="font-family:var(--mono)">${k.volume}</td>
          <td>${progBar(k.difficulty, diffColor)}</td>
          <td>${intentBadge(k.intent)}</td>
          <td>${progBar(k.opportunity, oppColor)}</td>
        </tr>`;
      });

      html += `</tbody></table>`;
      setHTML("kw-result", html);
    } catch (e) {
      setHTML("kw-result", errorHTML(e.message));
    }
    hide("kw-loader");
  },

  /* ── Intent Classifier ──────────────────────────────────────────────── */
  async intent() {
    const query = document.getElementById("intent-input").value.trim();
    if (!query) return;
    show("intent-loader"); setHTML("intent-result", "");
    try {
      const d = await apiFetch("intent", { query });
      const intentColors = {
        informational: "#6c8ef7",
        navigational:  "#3ecf8e",
        transactional: "#f6a623",
        commercial:    "#d06af7",
      };
      const col = intentColors[d.intent] || "#6c8ef7";
      const html = `
        <div class="intent-card">
          <div class="intent-card__query"><span>Query:</span>"${query}"</div>
          <div class="intent-main">
            <div class="intent-type" style="color:${col}">${d.intent}</div>
            <div class="confidence-bar"><div class="confidence-fill" style="width:${d.confidence}%;background:${col}"></div></div>
            <div class="confidence-pct" style="color:${col}">${d.confidence}%</div>
          </div>
          <div class="intent-reason">${d.reason}</div>
          <div class="meta-grid">
            <div class="meta-item"><div class="meta-item__label">Content type</div><div class="meta-item__value">${d.content_type}</div></div>
            <div class="meta-item"><div class="meta-item__label">Funnel stage</div><div class="meta-item__value">${d.funnel_stage}</div></div>
            <div class="meta-item" style="grid-column:1/-1"><div class="meta-item__label">Recommended format</div><div class="meta-item__value">${d.recommended_format}</div></div>
          </div>
          <div class="section-label" style="margin-bottom:8px">Detected signals</div>
          <div class="signals">${(d.signals || []).map((s) => `<span class="signal-tag">${s}</span>`).join("")}</div>
        </div>`;
      setHTML("intent-result", html);
    } catch (e) {
      setHTML("intent-result", errorHTML(e.message));
    }
    hide("intent-loader");
  },

  /* ── Competitor Analysis ────────────────────────────────────────────── */
  async competitors() {
    const niche = document.getElementById("comp-input").value.trim();
    if (!niche) return;
    show("comp-loader"); setHTML("comp-result", "");
    try {
      const comps = await apiFetch("competitors", { niche });
      let html = `<div class="section-label" style="margin-bottom:16px">Strategy comparison</div><div class="comp-grid">`;
      comps.forEach((c) => {
        html += `
          <div class="comp-card ${c.is_you ? "is-you" : ""}">
            <div class="comp-card__name">
              ${c.name} ${c.is_you ? `<span class="badge badge-info">You</span>` : ""}
            </div>
            <div class="comp-card__domain">${c.domain}</div>
            ${Object.entries(c.stats).map(([k, v]) => `
              <div class="comp-stat">
                <span class="comp-stat__key">${k.replace(/_/g, " ")}</span>
                <span class="comp-stat__val">${v}</span>
              </div>`).join("")}
          </div>`;
      });
      html += `</div>`;
      setHTML("comp-result", html);
    } catch (e) {
      setHTML("comp-result", errorHTML(e.message));
    }
    hide("comp-loader");
  },

  /* ── Gap Finder ──────────────────────────────────────────────────────── */
  async gaps() {
    const niche = document.getElementById("gap-input").value.trim();
    if (!niche) return;
    show("gap-loader"); setHTML("gap-result", "");
    try {
      const gaps = await apiFetch("gaps", { niche });
      let html   = `<div class="section-label" style="margin-bottom:12px">Untapped opportunities</div><div class="gap-list">`;
      gaps.forEach((g) => {
        const kdCol = g.difficulty <= 25 ? "#3ecf8e" : g.difficulty <= 45 ? "#f6a623" : "#e05252";
        const kdBg  = g.difficulty <= 25 ? "rgba(62,207,142,0.12)" : g.difficulty <= 45 ? "rgba(246,166,35,0.12)" : "rgba(224,82,82,0.12)";
        html += `
          <div class="gap-item">
            <div>
              <div class="gap-item__kw">${g.keyword}</div>
              <div class="gap-item__why">${g.why_opportunity}</div>
            </div>
            <div class="gap-item__meta">
              <div class="gap-item__vol">${g.monthly_volume}/mo</div>
              <span class="kd-tag" style="color:${kdCol};background:${kdBg}">KD ${g.difficulty}</span>
              <div style="font-size:11px;color:var(--muted);margin-top:4px">${g.competitors_ranking} competitors rank</div>
            </div>
          </div>`;
      });
      html += `</div>`;
      setHTML("gap-result", html);
    } catch (e) {
      setHTML("gap-result", errorHTML(e.message));
    }
    hide("gap-loader");
  },

  /* ── URL Scraper ─────────────────────────────────────────────────────── */
  async scrape() {
    const url = document.getElementById("scrape-input").value.trim();
    if (!url) return;
    show("scrape-loader"); setHTML("scrape-result", "");
    try {
      const d = await apiFetch("scrape", { url });
      if (d.error) throw new Error(d.error);

      const a  = d.analysis || {};
      const seoColor = a.seo_score >= 70 ? "#3ecf8e" : a.seo_score >= 45 ? "#f6a623" : "#e05252";

      const signalIcon = (sig) => {
        if (/good|optimal|long-form|single H1/.test(sig)) return `<span class="signal-icon signal-good">✓</span>`;
        if (/missing|issue|short/.test(sig)) return `<span class="signal-icon signal-bad">✗</span>`;
        return `<span class="signal-icon signal-warn">⚠</span>`;
      };

      const html = `
        <div class="scrape-card">
          <div class="scrape-card__title">${d.title || "No title"}</div>
          <div class="scrape-card__url">${url}</div>
          <div class="scrape-meta">
            <div class="metric-card"><div class="metric-card__label">SEO score</div><div class="metric-card__value" style="color:${seoColor}">${a.seo_score ?? "—"}</div></div>
            <div class="metric-card"><div class="metric-card__label">Word count</div><div class="metric-card__value">${(d.word_count ?? 0).toLocaleString()}</div></div>
            <div class="metric-card"><div class="metric-card__label">Internal links</div><div class="metric-card__value">${d.internal_links?.length ?? 0}</div></div>
            <div class="metric-card"><div class="metric-card__label">External links</div><div class="metric-card__value">${d.external_links?.length ?? 0}</div></div>
          </div>
          ${d.meta_description ? `<div style="margin-bottom:16px"><div class="section-label">Meta description</div><p style="font-size:13px;color:var(--muted)">${d.meta_description}</p></div>` : ""}
          <div class="section-label">SEO signals</div>
          ${(a.signals || ["No analysis available"]).map((s) => `
            <div class="scrape-signal">${signalIcon(s)}<span>${s}</span></div>`).join("")}
        </div>`;
      setHTML("scrape-result", html);
    } catch (e) {
      setHTML("scrape-result", errorHTML(e.message));
    }
    hide("scrape-loader");
  },
};
