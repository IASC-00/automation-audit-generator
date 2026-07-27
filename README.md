# Automation Audit Generator

A business answers a short questionnaire about how it currently operates — what gets repeated, how often, how long it takes, how many people touch it — and the service returns a scored report ranking what is worth automating first.

**Live:** https://audit.iswain.dev
**Stack:** Python · FastAPI · Pydantic · SQLite

The value is the ranking, not the list. Most owners can name ten things they wish were automatic; what they cannot do is say which one pays for itself first. The scoring is explicit and repeatable, so two businesses answering the same way get the same recommendation, and the reasoning behind a recommendation can be explained rather than asserted.

## Run it locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8077
```

Then open `http://127.0.0.1:8077/`. No API keys — the scoring is entirely local.

Flow: `/` (questionnaire) → `POST /api/audit` → `/report/{slug}` (report + PDF download).

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q
```

Covers the questionnaire, an audit submit/report round-trip, input validation, the favicon route, and a regression test for a submit-500 that shipped once and should not again.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/questions` | The 5 categories and their weighted questions |
| POST | `/api/audit` | Score answers → store → return the result (`slug`, scores, recommendations) |
| GET | `/api/report/{slug}` | Fetch a stored result as JSON |
| POST | `/api/lead` | Capture a reader of a finished report. Stores only — sends nothing |
| GET | `/api/admin/stats` | Row counts by industry, plus lead count |
| GET | `/api/admin/leads` | The captured list, newest first |
| GET | `/` · `/report/{slug}` · `/favicon.ico` | Static frontend |

**Admin auth.** `/api/admin/*` is gated by `AUDIT_ADMIN_TOKEN` (sent as `x-admin-token`).
**With the variable unset both endpoints stay open**, which is how they have always behaved — so
setting it is a deployment decision, not a silent break. Now that addresses are stored here, set it.

`POST /api/audit` body: `{"industry": "generic", "business_name": "...", "answers": {"<question_id>": <option_index>, ...}}`

## Layout

```
app/main.py                    FastAPI routes, SQLite, rate limiting (10/min on /api/audit)
app/engine/scoring.py          score_answers(), QUESTIONS, CATEGORIES
                               (intake, follow_up, scheduling, reporting, repetitive)
app/engine/recommendations.py  get_recommendations(), top_priorities()
frontend/                      questionnaire, report page, vendored jsPDF
tests/                         pytest
```

The scoring and recommendation rules live in `app/engine/`, deliberately separate from the routes. That is what makes them testable — the rules can be exercised directly without going through HTTP, and changing a weighting never means touching a request handler.

## Implementation notes

- **Validation at the boundary.** Pydantic models reject malformed input with a useful error rather than letting it fail deeper in.
- **Rate limited.** `/api/audit` is the endpoint worth abusing; slowapi caps it at 10/min.
- **jsPDF is vendored rather than loaded from a CDN**, so the PDF export works offline and behind a blocking proxy.
- **Deployment.** Runs in a container on a server I administer, behind a reverse proxy that terminates TLS. It previously ran on a hosted free tier and went offline when the credit was exhausted, which is why it now runs on infrastructure I control.

---

Built by Ian Swain — [iswain.dev](https://iswain.dev)
