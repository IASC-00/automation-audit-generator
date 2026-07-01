"""Smoke + regression tests for the Automation Audit Generator API.

Run: .venv/bin/pytest -q   (needs requirements-dev.txt installed)
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Point the DB at a throwaway file so tests never touch the real audits.db."""
    monkeypatch.setattr(main_module, "DB_PATH", tmp_path / "test_audits.db")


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
