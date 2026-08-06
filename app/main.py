"""
Automation Audit Generator — FastAPI backend
Run: uvicorn app.main:app --reload --port 8000
"""

import os
import re
import secrets
import sqlite3
import sys
import urllib.parse
import urllib.request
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

from .models import (
    AuditRequest,
    AuditResult,
    CategoryResult,
    LeadRequest,
    Recommendation,
)
from .engine.scoring import score_answers, QUESTIONS, CATEGORIES, CATEGORY_LABELS
from .engine.recommendations import get_recommendations, top_priorities

def _const_eq(a: str, b: str) -> bool:
    """Constant-time comparison that tolerates non-ASCII input.

    `secrets.compare_digest` is `hmac.compare_digest`, which raises TypeError on
    a str containing non-ASCII. The value compared is a request header and so is
    attacker-controlled: one accented character in x-admin-token returned an
    unhandled 500 instead of 403. Encoding to bytes first accepts any input and
    keeps the timing property.
    """
    return secrets.compare_digest(
        a.encode("utf-8", "surrogateescape"), b.encode("utf-8", "surrogateescape")
    )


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
    conn.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL,
            email TEXT NOT NULL,
            name TEXT,
            business_name TEXT,
            note TEXT,
            created_at TEXT NOT NULL,
            UNIQUE (slug, email)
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


@app.post("/api/lead", status_code=201)
# Matches /api/audit. 5/min sat exactly on the test suite's own usage, so any new
# test would have failed on the limiter rather than on the behaviour under test.
@limiter.limit("10/minute")
def submit_lead(request: Request, req: LeadRequest):
    """Capture a reader of a finished report who wants the problems fixed.

    The report is the qualification: by the time someone submits this they have
    already told us their intake is manual and their admin is eating hours. This
    endpoint stores it, then POSTs it to LEAD_NOTIFY_WEBHOOK if one is set.
    With that env var unset it only stores, which is the old behaviour.
    """
    db = get_db()
    exists = db.execute("SELECT 1 FROM audits WHERE slug=?", (req.slug,)).fetchone()
    if not exists:
        db.close()
        raise HTTPException(404, "Report not found")

    # Re-submitting the same address against the same report is a no-op rather
    # than an error — a double-click must not read as a failure to the reader.
    db.execute(
        """INSERT INTO leads (slug, email, name, business_name, note, created_at)
           VALUES (?,?,?,?,?,?)
           ON CONFLICT(slug, email) DO NOTHING""",
        (
            req.slug,
            req.email.strip().lower(),
            req.name,
            req.business_name,
            req.note,
            datetime.now(UTC).isoformat(),
        ),
    )
    db.commit()
    db.close()

    # Stored first, notified second. If the notify fails the lead is still safe.
    _notify_lead(
        {
            "slug": req.slug,
            "email": req.email.strip().lower(),
            "name": req.name,
            "business_name": req.business_name,
            "note": req.note,
            "at": datetime.now(UTC).isoformat(),
        }
    )
    return {"ok": True}


def _notify_payload(lead: dict) -> dict:
    """Build the webhook body — a bare arrival signal unless details are opted in.

    WHY REDACTED BY DEFAULT: the webhook URL is the only secret this path has.
    `_notify_lead` cannot send an auth header, so any receiver is authenticated
    purely by knowing its URL, and hosted receivers (ntfy.sh and friends) put the
    body in front of whoever holds it. A lead's email address and their written
    note about what is broken in their business should not be the thing that
    leaks if that URL is guessed, logged by a proxy, or pasted somewhere.

    The slug alone is enough to act on: it says a lead arrived and which report
    it came from, and `/api/admin/leads` — which IS behind a token — has the rest.

    Set LEAD_NOTIFY_INCLUDE_DETAILS=1 only when the receiver is private (a
    self-hosted endpoint), never for a hosted topic URL.
    """
    payload = {
        "event": "lead",
        "slug": lead["slug"],
        "at": lead["at"],
        "message": (
            f"New lead on audit report {lead['slug']} — details at /api/admin/leads"
        ),
    }
    if os.environ.get("LEAD_NOTIFY_INCLUDE_DETAILS") == "1":
        payload.update(
            {
                "email": lead["email"],
                "name": lead["name"],
                "business_name": lead["business_name"],
                "note": lead["note"],
            }
        )
    return payload


def _notify_lead(lead: dict) -> None:
    """POST a captured lead to LEAD_NOTIFY_WEBHOOK, if one is configured.

    WHY THIS EXISTS: /api/lead stored leads and told nobody. The report ends
    with "you'll hear back from one person, not a sequence" — and then nothing
    happened unless someone manually queried the admin endpoint. Four days after
    capture went live the table was still empty, so the silence had never even
    been noticed.

    Deliberately a webhook rather than SMTP: it needs no mail credentials on the
    box, and it works with anything that accepts a POST.

    Disabled unless LEAD_NOTIFY_WEBHOOK is set. THE LEAD IS ALREADY COMMITTED
    BEFORE THIS RUNS and every failure is swallowed — a broken or slow webhook
    must never cost a captured lead, which is the whole point of the endpoint.
    """
    url = os.environ.get("LEAD_NOTIFY_WEBHOOK")
    if not url:
        return

    # Only ever open http(s). The env var is operator-set rather than user
    # input, but urlopen honours file:// and custom schemes, so a typo or a
    # bad deploy could turn this into a local file read. Refuse anything else.
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme not in ("http", "https"):
        print(
            f"[lead-notify] refusing LEAD_NOTIFY_WEBHOOK with scheme {scheme!r}"
            " — only http/https are allowed",
            file=sys.stderr,
        )
        return

    try:
        body = json.dumps(_notify_payload(lead)).encode("utf-8")
        req = urllib.request.Request(  # noqa: S310 — scheme restricted to http(s) above
            url, data=body, headers={"Content-Type": "application/json"}
        )
        urllib.request.urlopen(req, timeout=5).read(1)  # noqa: S310 — same
    except Exception as exc:
        # Deliberately swallowed. The lead is already committed; a broken or
        # slow webhook must not turn a captured lead into a 500 for the reader.
        # Logged so the silence is visible in the container logs.
        print(f"[lead-notify] webhook POST failed: {exc!r}", file=sys.stderr)


def _require_admin(request: Request) -> None:
    """Gate admin reads behind a token when one is configured.

    Opt-in by design: with AUDIT_ADMIN_TOKEN unset the endpoint stays open, which
    is how it has always behaved, so setting it is a deployment decision and not a
    silent breaking change. Once leads are stored here, set it.
    """
    expected = os.environ.get("AUDIT_ADMIN_TOKEN")
    if not expected:
        return
    supplied = request.headers.get("x-admin-token", "")
    if not _const_eq(supplied, expected):
        raise HTTPException(403, "Forbidden")


@app.get("/api/admin/stats")
def admin_stats(request: Request):
    _require_admin(request)
    db = get_db()
    rows = db.execute(
        "SELECT industry, COUNT(*) as count FROM audits GROUP BY industry"
    ).fetchall()
    total = db.execute("SELECT COUNT(*) as n FROM audits").fetchone()["n"]
    leads = db.execute("SELECT COUNT(*) as n FROM leads").fetchone()["n"]
    db.close()
    return {
        "total": total,
        "leads": leads,
        "by_industry": [dict(r) for r in rows],
        "admin_token_set": bool(os.environ.get("AUDIT_ADMIN_TOKEN")),
    }


@app.get("/api/admin/leads")
def admin_leads(request: Request, limit: int = 100):
    """The captured list. Gated by the same token as stats."""
    _require_admin(request)
    limit = max(1, min(limit, 500))
    db = get_db()
    rows = db.execute(
        """SELECT l.slug, l.email, l.name, l.business_name, l.note, l.created_at,
                  a.industry, a.business_name AS audit_business
           FROM leads l LEFT JOIN audits a ON a.slug = l.slug
           ORDER BY l.created_at DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    db.close()
    return {"count": len(rows), "leads": [dict(r) for r in rows]}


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
