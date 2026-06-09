# Competitor Analysis + Search Intent Analyzer

An AI-powered tool to identify keyword opportunities, classify search intent,
and benchmark content strategies against competitors.

## Project Structure

```
competitor-analyzer/
├── api/
│   └── server.js          # Node.js / Express API server
├── backend/
│   ├── nlp/
│   │   └── analyzer.py    # Keyword research, intent classification, gap finder
│   └── scrapers/
│       └── scraper.py     # URL scraper + SEO signal extractor
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   └── js/app.js
├── package.json
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Install Node.js dependencies
```bash
npm install
```

### 2. (Optional) Install Python extras
```bash
pip install -r requirements.txt
```
The core analyzer runs on Python stdlib only — no installs required for basic use.

### 3. Start the server
```bash
npm start
# or, for auto-reload during development:
npm run dev
```

### 4. Open in browser
```
http://localhost:3000
```

## Features

| Tab | What it does |
|-----|-------------|
| **Keyword Research** | Enter a topic → get volume, difficulty, intent, and opportunity scores for 8+ keywords |
| **Intent Classifier** | Paste any query → classify as informational / navigational / transactional / commercial with confidence score and content recommendations |
| **Competitor Analysis** | Enter your niche → side-by-side comparison of domain authority, traffic, content length, and publishing frequency |
| **Gap Finder** | Find untapped keywords competitors rank for that you're missing |
| **URL Scraper** | Fetch any URL → SEO score, word count, heading structure, internal/external links |

## API Endpoints

| Method | Endpoint | Body | Description |
|--------|----------|------|-------------|
| POST | `/api/keywords` | `{ "topic": "..." }` | Keyword analysis |
| POST | `/api/intent` | `{ "query": "..." }` | Intent classification |
| POST | `/api/competitors` | `{ "niche": "..." }` | Competitor comparison |
| POST | `/api/gaps` | `{ "niche": "..." }` | Keyword gap finder |
| POST | `/api/scrape` | `{ "url": "https://..." }` | URL scraper |
| GET  | `/api/health` | — | Server health check |

## Tech Stack

- **Backend**: Python 3 (NLP, scraping) — stdlib only, no extra installs required
- **API**: Node.js + Express
- **Frontend**: Vanilla HTML / CSS / JavaScript (no framework, no build step)

## Extending with Real Data

To swap in real keyword data, edit `backend/nlp/analyzer.py`:
- Replace `analyze_keywords()` with calls to Ahrefs / Semrush / DataForSEO APIs
- Replace `simulate_competitors()` with live Moz / Majestic data
- Add `spacy` NLP pipeline to `classify_intent()` for transformer-based accuracy
