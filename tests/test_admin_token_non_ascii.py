"""A non-ASCII admin token must be rejected, not crash the request.

`secrets.compare_digest` is `hmac.compare_digest`, which raises TypeError on a
str containing non-ASCII. The value compared is the x-admin-token header, so it
is attacker-controlled — one accented character returned an unhandled 500
instead of 403. Only reachable once AUDIT_ADMIN_TOKEN is set, which is the
recommended production configuration.

Found by a portfolio-wide sweep after the same defect appeared in two other
repositories.
"""

from app.main import _const_eq


def test_rejects_non_ascii_without_raising():
    assert _const_eq("ü", "abc") is False
    assert _const_eq("🙂", "abc") is False


def test_matches_equal_ascii():
    assert _const_eq("tok", "tok") is True


def test_rejects_unequal_ascii():
    assert _const_eq("tok", "tok2") is False


def test_handles_surrogates_from_environ():
    assert _const_eq("a\udcff", "b") is False
    assert _const_eq("a\udcff", "a\udcff") is True
