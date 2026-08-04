"""Smoke + regression tests for the Automation Audit Generator API.

Run: .venv/bin/pytest -q   (needs requirements-dev.txt installed)
"""

import json

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Point the DB at a throwaway file so tests never touch the real audits.db."""
    monkeypatch.setattr(main_module, "DB_PATH", tmp_path / "test_audits.db")


@pytest.fixture(autouse=True)
def no_rate_limit(monkeypatch):
    """Take the limiter out of the suite's way.

    /api/audit is capped at 10/min and nearly every test creates an audit to have
    something to act on, so the cap was sitting right on the suite's own usage:
    adding tests made unrelated ones fail with 429 rather than on the behaviour
    under test. The limit is a deployment concern; exercise it deliberately if it
    ever needs covering, not accidentally on every other assertion.
    """
    monkeypatch.setattr(main_module.limiter, "enabled", False)


def _all_question_ids():
    resp = client.get("/api/questions")
    assert resp.status_code == 200
    data = resp.json()
    return [q["id"] for cat in data["categories"] for q in cat["questions"]]


def test_questions_endpoint():
    resp = client.get("/api/questions")
    assert resp.status_code == 200
    keys = [c["key"] for c in resp.json()["categories"]]
    assert keys == ["intake", "follow_up", "scheduling", "reporting", "repetitive"]


def test_index_served():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Automation" in resp.text


def test_favicon_served():
    resp = client.get("/favicon.ico")
    assert resp.status_code == 200
    assert "svg" in resp.headers["content-type"]


def test_audit_submit_all_manual_regression():
    """Regression for the 500: `answers` once had ge/le on the dict *container*,
    which pydantic v2 rejects with TypeError on every submit. All-manual answers
    (index 0) must now score 0/100 with recommendations."""
    answers = {qid: 0 for qid in _all_question_ids()}
    resp = client.post(
        "/api/audit",
        json={"industry": "generic", "business_name": "Test Co", "answers": answers},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["overall_score"] == 0.0
    assert data["overall_opportunity"] == 100.0
    assert len(data["top_priorities"]) >= 1
    assert data["slug"]


def test_audit_report_roundtrip():
    answers = {qid: 1 for qid in _all_question_ids()}
    submit = client.post(
        "/api/audit", json={"industry": "restaurant", "answers": answers}
    )
    assert submit.status_code == 200
    slug = submit.json()["slug"]
    report = client.get(f"/api/report/{slug}")
    assert report.status_code == 200
    assert report.json()["slug"] == slug


def test_audit_rejects_negative_index():
    """A negative option index must be rejected (422), not silently wrap to the
    last option via Python negative indexing."""
    answers = {qid: 0 for qid in _all_question_ids()}
    answers[next(iter(answers))] = -1
    resp = client.post("/api/audit", json={"industry": "generic", "answers": answers})
    assert resp.status_code == 422


def test_report_not_found():
    resp = client.get("/api/report/nope-not-a-real-slug")
    assert resp.status_code == 404


def test_report_page_rejects_malformed_slug():
    """serve_report() guards the HTML /report/{slug} route with _SLUG_RE — a
    malformed slug (wrong length or illegal chars) must 404 before serving.
    Uses clean strings that the HTTP client won't path-normalize or re-encode."""
    assert client.get("/report/" + "a" * 20).status_code == 404  # too long (>16)
    assert client.get("/report/ab").status_code == 404  # too short (<4)
    assert client.get("/report/bad_chars!!").status_code == 404  # illegal char


def _make_audit() -> str:
    """Submit a valid audit and return its slug."""
    answers = {qid: 0 for qid in _all_question_ids()}
    resp = client.post(
        "/api/audit",
        json={
            "industry": "generic",
            "business_name": "Lead Test Co",
            "answers": answers,
        },
    )
    assert resp.status_code == 200
    return resp.json()["slug"]


def test_lead_capture_round_trip():
    """A reader of a finished report can leave an address against it."""
    slug = _make_audit()
    resp = client.post(
        "/api/lead",
        json={
            "slug": slug,
            "email": "Owner@Example.com",
            "name": "Pat",
            "note": "call me",
        },
    )
    assert resp.status_code == 201
    assert resp.json() == {"ok": True}


def test_lead_is_idempotent_per_report():
    """A double-click must not read as a failure to the reader."""
    slug = _make_audit()
    body = {"slug": slug, "email": "dupe@example.com"}
    assert client.post("/api/lead", json=body).status_code == 201
    assert client.post("/api/lead", json=body).status_code == 201


def test_lead_requires_a_real_report():
    """Capture is anchored to a report that exists — no orphan rows."""
    resp = client.post(
        "/api/lead", json={"slug": "notareal", "email": "someone@example.com"}
    )
    assert resp.status_code == 404


def test_lead_rejects_malformed_email():
    slug = _make_audit()
    resp = client.post("/api/lead", json={"slug": slug, "email": "not-an-email"})
    assert resp.status_code == 422


def test_admin_open_when_no_token_configured(monkeypatch):
    """Backwards compatible: unset token leaves the endpoint as it always was."""
    monkeypatch.delenv("AUDIT_ADMIN_TOKEN", raising=False)
    resp = client.get("/api/admin/stats")
    assert resp.status_code == 200
    assert resp.json()["admin_token_set"] is False


def test_admin_gated_when_token_configured(monkeypatch):
    """With a token set, stats and leads both require it."""
    monkeypatch.setenv("AUDIT_ADMIN_TOKEN", "s3cret")
    assert client.get("/api/admin/stats").status_code == 403
    assert client.get("/api/admin/leads").status_code == 403
    ok = client.get("/api/admin/stats", headers={"x-admin-token": "s3cret"})
    assert ok.status_code == 200
    assert ok.json()["admin_token_set"] is True
    assert (
        client.get("/api/admin/stats", headers={"x-admin-token": "wrong"}).status_code
        == 403
    )


def test_admin_leads_lists_captured_rows(monkeypatch):
    monkeypatch.delenv("AUDIT_ADMIN_TOKEN", raising=False)
    slug = _make_audit()
    client.post("/api/lead", json={"slug": slug, "email": "listed@example.com"})
    resp = client.get("/api/admin/leads")
    assert resp.status_code == 200
    assert any(r["email"] == "listed@example.com" for r in resp.json()["leads"])


# --- webhook notify: what actually leaves the box -------------------------


def _capture_webhook(monkeypatch):
    """Intercept urlopen and hand back the decoded body the notifier posted."""
    sent = {}

    def fake_urlopen(req, timeout=None):
        sent["url"] = req.full_url
        sent["body"] = json.loads(req.data.decode())

        class _Resp:
            def read(self, _n=None):
                return b""

        return _Resp()

    monkeypatch.setattr(main_module.urllib.request, "urlopen", fake_urlopen)
    return sent


def test_notify_fires_when_webhook_configured(monkeypatch):
    monkeypatch.setenv("LEAD_NOTIFY_WEBHOOK", "https://example.invalid/hook")
    sent = _capture_webhook(monkeypatch)
    slug = _make_audit()
    client.post("/api/lead", json={"slug": slug, "email": "fires@example.com"})
    assert sent["url"] == "https://example.invalid/hook"
    assert sent["body"]["slug"] == slug


def test_notify_redacts_pii_by_default(monkeypatch):
    """THE POINT OF THE REDACTION: the receiver is authenticated only by knowing
    its URL, so the lead's address and their note must not be in the body."""
    monkeypatch.setenv("LEAD_NOTIFY_WEBHOOK", "https://example.invalid/hook")
    monkeypatch.delenv("LEAD_NOTIFY_INCLUDE_DETAILS", raising=False)
    sent = _capture_webhook(monkeypatch)
    slug = _make_audit()
    client.post(
        "/api/lead",
        json={
            "slug": slug,
            "email": "private@example.com",
            "name": "Pat",
            "business_name": "Private Co",
            "note": "our billing is a mess",
        },
    )
    body = sent["body"]
    assert body["event"] == "lead"
    assert slug in body["message"]
    for leaked in ("email", "name", "business_name", "note"):
        assert leaked not in body, f"{leaked} must not leave the box by default"
    # belt and braces — no PII value anywhere in the serialised payload
    blob = json.dumps(body)
    assert "private@example.com" not in blob
    assert "our billing is a mess" not in blob


def test_notify_includes_details_when_explicitly_opted_in(monkeypatch):
    """Opt-in for a private receiver only."""
    monkeypatch.setenv("LEAD_NOTIFY_WEBHOOK", "https://example.invalid/hook")
    monkeypatch.setenv("LEAD_NOTIFY_INCLUDE_DETAILS", "1")
    sent = _capture_webhook(monkeypatch)
    slug = _make_audit()
    client.post(
        "/api/lead",
        json={"slug": slug, "email": "shared@example.com", "note": "call me"},
    )
    assert sent["body"]["email"] == "shared@example.com"
    assert sent["body"]["note"] == "call me"


def test_notify_silent_when_unconfigured(monkeypatch):
    monkeypatch.delenv("LEAD_NOTIFY_WEBHOOK", raising=False)
    sent = _capture_webhook(monkeypatch)
    slug = _make_audit()
    client.post("/api/lead", json={"slug": slug, "email": "quiet@example.com"})
    assert sent == {}


def test_notify_refuses_non_http_scheme(monkeypatch):
    """A typo must not turn the notifier into a local file read."""
    monkeypatch.setenv("LEAD_NOTIFY_WEBHOOK", "file:///etc/passwd")
    sent = _capture_webhook(monkeypatch)
    slug = _make_audit()
    client.post("/api/lead", json={"slug": slug, "email": "scheme@example.com"})
    assert sent == {}


def test_lead_survives_a_broken_webhook(monkeypatch):
    """The lead is committed before notify runs and failures are swallowed."""
    monkeypatch.setenv("LEAD_NOTIFY_WEBHOOK", "https://example.invalid/hook")
    monkeypatch.delenv("AUDIT_ADMIN_TOKEN", raising=False)

    def boom(req, timeout=None):
        raise OSError("receiver down")

    monkeypatch.setattr(main_module.urllib.request, "urlopen", boom)
    slug = _make_audit()
    resp = client.post("/api/lead", json={"slug": slug, "email": "kept@example.com"})
    assert resp.status_code == 201
    listed = client.get("/api/admin/leads").json()["leads"]
    assert any(r["email"] == "kept@example.com" for r in listed)
