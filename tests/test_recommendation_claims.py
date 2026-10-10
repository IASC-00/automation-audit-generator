"""The report goes to strangers under the owner's name, so its advice must not carry
statistics nobody can source, magnitude claims, or pricing claims that go stale."""

import re

import pytest

from app.engine.recommendations import LOW_THRESHOLD, MEDIUM_THRESHOLD, RULES

ROWS = [(cat, thr, prio, title, f"{desc} {hint}") for cat, rules in RULES.items() for thr, prio, title, desc, hint in rules]
IDS = [r[3] for r in ROWS]

# The only digits the advice may contain are these two reminder schedules.
ALLOWED_NUMBERS = ("Day 1, Day 4, Day 10", "3, 7 and 14 days")
MAGNITUDE = re.compile(
    r"\bhalf\b|\bdoubles?\b|\btwice\b|fold\b|\bpercent\b|\bper cent\b|\btimes (?:more|less|as)\b|\bout of\b"
    r"|\bstudies\b|\bresearch\b|\bon average\b|\bmost\b|[%×]",
    re.IGNORECASE,
)
PRICING = re.compile(r"\bfree\b|\$|\bno[- ]cost\b|\btiers?\b|\bplans?\b|\btrial\b|\bopen source\b", re.IGNORECASE)

# Scoring and layout depend on these; a rewrite of the wording must not move them.
PINNED = [
    ("intake", LOW_THRESHOLD, "high", "Automate your lead intake form"),
    ("intake", LOW_THRESHOLD, "high", "Set up an instant auto-reply"),
    ("intake", MEDIUM_THRESHOLD, "medium", "Add a pre-qualification step"),
    ("follow_up", LOW_THRESHOLD, "high", "Build a 3-touch follow-up sequence"),
    ("follow_up", LOW_THRESHOLD, "high", "Automate project update emails"),
    ("follow_up", MEDIUM_THRESHOLD, "medium", "Add an automated review request"),
    ("scheduling", LOW_THRESHOLD, "high", "Replace email scheduling with a booking link"),
    ("scheduling", LOW_THRESHOLD, "high", "Enable automatic appointment reminders"),
    ("scheduling", MEDIUM_THRESHOLD, "medium", "Add a self-service reschedule link"),
    ("reporting", LOW_THRESHOLD, "high", "Stop doing manual data entry"),
    ("reporting", LOW_THRESHOLD, "high", "Use invoice templates"),
    ("reporting", MEDIUM_THRESHOLD, "medium", "Set up payment tracking reminders"),
    ("repetitive", LOW_THRESHOLD, "high", "Audit your top 3 time-wasting tasks"),
    ("repetitive", LOW_THRESHOLD, "high", "Create a client onboarding sequence"),
    ("repetitive", MEDIUM_THRESHOLD, "medium", "Batch and schedule your social content"),
]


def _without_allowed_numbers(text):
    for phrase in ALLOWED_NUMBERS:
        text = text.replace(phrase, "")
    return text


@pytest.mark.parametrize("cat,thr,prio,title,text", ROWS, ids=IDS)
def test_advice_states_no_figure(cat, thr, prio, title, text):
    left = re.findall(r"\d[\d,.]*", _without_allowed_numbers(text))
    assert not left, f"{title!r} states a figure with no source: {left} in {text!r}"


@pytest.mark.parametrize("cat,thr,prio,title,text", ROWS, ids=IDS)
def test_advice_makes_no_magnitude_claim(cat, thr, prio, title, text):
    hit = MAGNITUDE.search(text)
    assert not hit, f"{title!r} makes a claim of size or frequency nobody can check: {hit.group(0)!r} in {text!r}"


@pytest.mark.parametrize("cat,thr,prio,title,text", ROWS, ids=IDS)
def test_advice_makes_no_pricing_claim(cat, thr, prio, title, text):
    hit = PRICING.search(text)
    assert not hit, f"{title!r} makes a pricing claim that can go stale: {hit.group(0)!r} in {text!r}"


def test_thresholds_priorities_and_titles_are_unchanged():
    assert [(cat, thr, prio, title) for cat, thr, prio, title, _ in ROWS] == PINNED
