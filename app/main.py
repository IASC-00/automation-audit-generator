"""
Automation Audit Generator — FastAPI backend
Run: uvicorn app.main:app --reload --port 8000
"""

import re
import secrets
import sqlite3
import json
from datetime import datetime, UTC
from pathlib import Path

_SLUG_RE = re.compile(r"^[A-Za-z0-9_\-]{4,16}$")

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from .models import AuditRequest, AuditResult, CategoryResult, Recommendation
from .engine.scoring import score_answers, QUESTIONS, CATEGORIES, CATEGORY_LABELS
from .engine.recommendations import get_recommendations, top_priorities

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Automation Audit Generator", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = Path(__file__).parent.parent / "data" / "audits.db"


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audits (
            slug TEXT PRIMARY KEY,
            industry TEXT,
            business_name TEXT,
            answers TEXT,
            result TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    return conn


# ── API routes ────────────────────────────────────────────────────────────────


@app.get("/api/questions")
def get_questions(industry: str = "generic"):
    """Return questions, optionally reordered for an industry."""
    return {
        "categories": [
            {
                "key": cat,
                "label": CATEGORY_LABELS[cat],
                "questions": QUESTIONS[cat],
            }
            for cat in CATEGORIES
        ]
    }


@app.post("/api/audit", response_model=AuditResult)
@limiter.limit("10/minute")
def submit_audit(request: Request, req: AuditRequest):
    audit_score = score_answers(req.answers)
    recs = get_recommendations(audit_score.categories)
    top = top_priorities(recs)
    slug = secrets.token_urlsafe(8)
    created_at = datetime.now(UTC).isoformat()

    result = AuditResult(
        slug=slug,
        industry=req.industry,
        business_name=req.business_name,
        overall_score=audit_score.overall,
        overall_opportunity=audit_score.opportunity,
        categories=[
            CategoryResult(
                key=c.key,
                label=c.label,
                score=c.score,
                opportunity=c.opportunity,
            )
            for c in audit_score.categories
        ],
        recommendations={k: [Recommendation(**r) for r in v] for k, v in recs.items()},
        top_priorities=[Recommendation(**r) for r in top],
        created_at=created_at,
    )

    db = get_db()
    db.execute(
        "INSERT INTO audits VALUES (?,?,?,?,?,?)",
        (
            slug,
            req.industry,
            req.business_name,
            json.dumps(req.answers),
            result.model_dump_json(),
            created_at,
        ),
    )
    db.commit()
    db.close()

    return result


@app.get("/api/report/{slug}", response_model=AuditResult)
def get_report(slug: str):
    db = get_db()
    row = db.execute("SELECT result FROM audits WHERE slug=?", (slug,)).fetchone()
    db.close()
    if not row:
        raise HTTPException(404, "Report not found")
    return JSONResponse(json.loads(row["result"]))


@app.get("/api/admin/stats")
def admin_stats():
    db = get_db()
    rows = db.execute(
        "SELECT industry, COUNT(*) as count FROM audits GROUP BY industry"
    ).fetchall()
    total = db.execute("SELECT COUNT(*) as n FROM audits").fetchone()["n"]
    db.close()
    return {
        "total": total,
        "by_industry": [dict(r) for r in rows],
    }


# ── Static frontend ───────────────────────────────────────────────────────────

FRONTEND = Path(__file__).parent.parent / "frontend"

app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/")
def serve_index():
    return FileResponse(FRONTEND / "index.html")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    # SVG favicon; browsers accept image/svg+xml for the default /favicon.ico request.
    return FileResponse(FRONTEND / "favicon.svg", media_type="image/svg+xml")


@app.get("/report/{slug}")
def serve_report(slug: str):
    # Slug is not used in the file path — always serves report.html.
    # Validate format anyway to reject obviously malformed requests early.
    if not _SLUG_RE.match(slug):
        raise HTTPException(404, "Report not found")
    return FileResponse(FRONTEND / "report.html")
