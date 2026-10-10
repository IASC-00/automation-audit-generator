"""
Rule-based recommendation engine.
Maps low category scores to specific, actionable suggestions.
"""

from .scoring import CategoryScore

# Threshold: score below this triggers recommendations
LOW_THRESHOLD = 50
MEDIUM_THRESHOLD = 75

# {category_key: [(score_max, priority, title, description, tool_hint)]}
RULES: dict[str, list[tuple]] = {
    "intake": [
        (
            LOW_THRESHOLD,
            "high",
            "Automate your lead intake form",
            "Right now every lead reaches you by hand. An online intake form collects contact details, "
            "what they need and their timeline, and sends them a confirmation straight away.",
            "Typeform, Jotform, or a simple form on your own site with an auto-reply",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Set up an instant auto-reply",
            "A lead who hears nothing may move on to the next business. An automatic confirmation tells "
            "them you have their message and when to expect a reply, which buys you time to answer properly.",
            "Most form tools include this; Mailchimp or Zapier with Gmail also work",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Add a pre-qualification step",
            "Stop spending calls on clients who aren't a fit. A short form of three to five questions "
            "filters leads before they reach your calendar.",
            "A short intake form in front of your booking link",
        ),
    ],
    "follow_up": [
        (
            LOW_THRESHOLD,
            "high",
            "Build a 3-touch follow-up sequence",
            "Leads that go quiet after one message have often just got busy, and without a system they "
            "are forgotten. A simple Day 1, Day 4, Day 10 email sequence gives each one a second and third nudge.",
            "Mailchimp, or a Zapier sequence",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Automate project update emails",
            "Clients who don't hear from you assume nothing is happening. Automatic emails at each "
            "milestone cut down the 'just checking in' calls.",
            "Email templates triggered by calendar events or project milestones",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Add an automated review request",
            "The easiest moment to ask a happy client for a review is right after delivery. An automatic "
            "email with a direct review link asks every time, so you don't have to remember.",
            "An email sent the day after a job is finished",
        ),
    ],
    "scheduling": [
        (
            LOW_THRESHOLD,
            "high",
            "Replace email scheduling with a booking link",
            "Booking by email takes several messages for every appointment. A booking link replaces "
            "them and lets clients book themselves at any hour.",
            "Calendly, Cal.com, or SavvyCal",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Enable automatic appointment reminders",
            "No-shows cost you time you could have billed. Automatic reminders the day before and an "
            "hour before mean fewer people forget, with no extra work once they are set up.",
            "Built into most booking tools, or text reminders through a service such as Twilio",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Add a self-service reschedule link",
            "When a client needs to move an appointment, the back-and-forth is friction for both sides. "
            "A reschedule link lets them do it themselves.",
            "Reschedule links are built into most booking tools",
        ),
    ],
    "reporting": [
        (
            LOW_THRESHOLD,
            "high",
            "Stop doing manual data entry",
            "If you type the same details into more than one place, connect them. Sending your intake "
            "form straight into a spreadsheet or customer list removes most of the retyping.",
            "Zapier or Make to send form submissions into Google Sheets or Airtable",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Use invoice templates",
            "Writing each invoice from scratch is slow and invites mistakes. A template or invoicing "
            "tool fills in the repeated parts for you.",
            "Wave, PayPal invoicing, or a Google Docs template",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Set up payment tracking reminders",
            "Chasing late payments by hand is uncomfortable and easy to put off. Automatic reminders at "
            "3, 7 and 14 days past due do the chasing for you.",
            "Most invoicing tools, such as Wave or FreshBooks, can send these",
        ),
    ],
    "repetitive": [
        (
            LOW_THRESHOLD,
            "high",
            "Audit your top 3 time-wasting tasks",
            "Most businesses have a few tasks done the same way every week that could be templated or "
            "automated. Naming them is the first step.",
            "Write down the three tasks you dread most. Start with those.",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Create a client onboarding sequence",
            "Sending contracts, welcome details and logins by hand each time is slow and inconsistent. "
            "A standard onboarding sequence runs the same way for every client once it is set up.",
            "An email sequence plus an e-signature tool such as Docusign or Dropbox Sign",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Batch and schedule your social content",
            "Posting one at a time interrupts your week. Writing a week of posts in one sitting and "
            "scheduling them keeps it to a single block of time.",
            "Buffer, or Meta Business Suite for Facebook and Instagram",
        ),
    ],
}


def get_recommendations(category_scores: list[CategoryScore]) -> dict[str, list[dict]]:
    """
    Returns {category_key: [recommendation_dicts]} for categories scoring below thresholds.
    Only returns recommendations for categories with real opportunity.
    """
    result: dict[str, list[dict]] = {}

    for cat in category_scores:
        recs = []
        for threshold, priority, title, desc, tool_hint in RULES.get(cat.key, []):
            if cat.score <= threshold:
                recs.append(
                    {
                        "priority": priority,
                        "title": title,
                        "description": desc,
                        "tool_hint": tool_hint,
                        "category": cat.label,
                    }
                )
        if recs:
            result[cat.key] = recs

    return result


def top_priorities(
    recommendations: dict[str, list[dict]], limit: int = 5
) -> list[dict]:
    """Return the top N high-priority recommendations across all categories."""
    all_recs = [r for recs in recommendations.values() for r in recs]
    high = [r for r in all_recs if r["priority"] == "high"]
    medium = [r for r in all_recs if r["priority"] == "medium"]
    return (high + medium)[:limit]
