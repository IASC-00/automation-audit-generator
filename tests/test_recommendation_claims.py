"""The report goes to strangers under the owner's name, so its advice must not carry
statistics nobody can source or pricing-tier claims that go stale."""

import re

import pytest

from app.engine.recommendations import RULES

ROWS = [(cat, title, desc, hint) for cat, rules in RULES.items() for _, _, title, desc, hint in rules]

# "21x", "50%", "20–30%", "15-30 minutes", "from 20 minutes to 2", "3–5 hours"
STATISTIC = re.compile(r"\d+\s*(?:x\b|%)|\d+\s*[–-]\s*\d+|\b\d+\s+(?:minutes?|hours?)\b", re.IGNORECASE)
PRICING_TIER = re.compile(r"free tier|\(free\b|free plan|\bfree for\b", re.IGNORECASE)


@pytest.mark.parametrize("cat,title,desc,hint", ROWS, ids=[r[1] for r in ROWS])
def test_description_has_no_unsourced_statistic(cat, title, desc, hint):
    assert not STATISTIC.search(desc), f"{title!r} states a figure with no source: {desc!r}"


@pytest.mark.parametrize("cat,title,desc,hint", ROWS, ids=[r[1] for r in ROWS])
def test_tool_hint_makes_no_pricing_claim(cat, title, desc, hint):
    assert not PRICING_TIER.search(hint), f"{title!r} names a pricing tier that can go stale: {hint!r}"


def test_every_category_still_has_its_three_rules():
    assert {k: len(v) for k, v in RULES.items()} == {
        "intake": 3, "follow_up": 3, "scheduling": 3, "reporting": 3, "repetitive": 3,
    }
