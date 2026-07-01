# Automation Audit Generator

The **paid front door** for GTM Venture 12 (AI Team Members / "digital ops team" managed automation service). A visitor answers a short questionnaire; the app scores where their manual hours go across five categories and returns a branded report with prioritized, tool-specific recommendations and a downloadable PDF. It also qualifies the buyer for a paid scoping call.

## Status
- Restored + working **locally** (2026-07-01). **Not deployed** — the previous Railway URL 404s. Deploy is deferred: the target is a full program templated per vertical (restaurants, bars, dental offices, schools), not a one-off host.
- Delivery for now: run it guided/local during a paid audit call.

## Run it
```bash
# from the repo root
uv venv .venv                                            # if the venv is missing
uv pip install -p .venv/bin/python -r requirements.txt   # runtime deps
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8077
```
Then open `http://127.0.0.1:8077/`.

Flow: `/` (questionnaire) → `POST /api/audit` → `/report/{slug}` (branded report + **Download PDF**).

## Tests
```bash
uv pip install -p .venv/bin/python -r requirements-dev.txt
.venv/bin/pytest -q
```
Covers the questionnaire, an audit submit/report round-trip, the favicon route, input validation, and a **regression test** for the submit-500 (see below).

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/questions` | The 5 categories + weighted questions |
| POST | `/api/audit` | Score answers → store → return the full result (`slug`, scores, recommendations) |
| GET | `/api/report/{slug}` | Fetch a stored result as JSON |
| GET | `/api/admin/stats` | Row counts by industry |
| GET | `/` · `/report/{slug}` · `/favicon.ico` | Static frontend |

`POST /api/audit` body: `{"industry": "generic", "business_name": "...", "answers": {"<question_id>": <option_index>, ...}}`.

## Layout
- `app/main.py` — FastAPI routes, SQLite (`data/audits.db`), slowapi rate-limit on `/api/audit` (10/min)
- `app/engine/scoring.py` — `score_answers()`, `QUESTIONS`, `CATEGORIES` (5: intake, follow_up, scheduling, reporting, repetitive)
- `app/engine/recommendations.py` — `get_recommendations()`, `top_priorities()`
- `frontend/` — `index.html` (questionnaire), `report.html` (branded report + client-side PDF), `favicon.svg`, `js/jspdf.umd.min.js` (vendored)

## Notes for the next build (see the venture roadmap)
- **jsPDF is now vendored locally** (`frontend/js/jspdf.umd.min.js`) so the PDF export works offline / behind a blocking VPN — no CDN dependency.
- The report CTA is intentionally **neutral** ("digital ops team", `#book` placeholder) — no personal/partnership name until the entity is set. Wire the real booking link per deployment.
- Known follow-ups: vertical-tuned question/recommendation sets; then the managed-service wrapper (see `12_Automation_Infrastructure_ROADMAP_*.md`).
