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
            "Every lead is currently reaching you manually. An automated intake form collects contact info, "
            "budget, and timeline — then sends an instant confirmation — without you lifting a finger.",
            "Typeform, JotForm, or a custom form with Formspree + auto-reply",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Set up an instant auto-reply",
            "Leads who don't hear back within 5 minutes are 21x less likely to convert. An automated "
            "confirmation email buys you time and signals professionalism.",
            "EmailJS, Mailchimp, or Zapier + Gmail",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Add a pre-qualification step",
            "Stop spending time on calls with clients who aren't a fit. A short pre-qual form (3–5 questions) "
            "filters leads before they reach your calendar.",
            "A short intake form before the Calendly booking link",
        ),
    ],
    "follow_up": [
        (
            LOW_THRESHOLD,
            "high",
            "Build a 3-touch follow-up sequence",
            "Most deals close after 3–5 follow-ups. Without a system, leads fall through the cracks. "
            "A simple Day 1 / Day 4 / Day 10 email sequence can recover 20–30% of non-responses.",
            "Mailchimp, ActiveCampaign free tier, or a Zapier sequence",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Automate project update emails",
            "Clients who don't hear from you assume nothing is happening. Automated milestone emails "
            "reduce 'just checking in' calls and build trust without extra work.",
            "Email templates triggered by calendar events or project milestones",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Add an automated review request",
            "Most satisfied clients will leave a review if asked at the right moment — right after delivery. "
            "An automated post-project email with a direct review link can double your review volume.",
            "A simple email 24 hours after project completion",
        ),
    ],
    "scheduling": [
        (
            LOW_THRESHOLD,
            "high",
            "Replace email scheduling with a booking link",
            "Back-and-forth scheduling emails waste 15–30 minutes per appointment. A booking link "
            "eliminates that entirely and lets clients self-schedule 24/7.",
            "Calendly free tier, Cal.com (open source), or SavvyCal",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Enable automatic appointment reminders",
            "No-shows cost you billable time. Automated reminders (24h and 1h before) cut no-show rates "
            "by 50–80% with zero ongoing effort.",
            "Built into Calendly, or a Twilio SMS + email combo",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Add a self-service reschedule link",
            "When clients need to reschedule, manual back-and-forth is friction for both sides. "
            "A reschedule link handles it automatically.",
            "Calendly reschedule links (included in free tier)",
        ),
    ],
    "reporting": [
        (
            LOW_THRESHOLD,
            "high",
            "Stop doing manual data entry",
            "If you're entering the same data in multiple places, there's a better way. Connecting your "
            "intake form to a simple spreadsheet or CRM eliminates most manual entry.",
            "Zapier or Make (free tier) to connect form submissions to Google Sheets or Airtable",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Use invoice templates",
            "Writing invoices from scratch wastes time and introduces errors. A template or invoicing tool "
            "cuts invoice creation from 20 minutes to 2.",
            "Wave (free), PayPal invoicing, or a Google Docs template",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Set up payment tracking reminders",
            "Chasing late payments manually is uncomfortable and time-consuming. Automated reminders at "
            "Day 3, 7, and 14 past due recover most late payments without awkward calls.",
            "Wave or FreshBooks free tier with auto-reminders",
        ),
    ],
    "repetitive": [
        (
            LOW_THRESHOLD,
            "high",
            "Audit your top 3 time-wasting tasks",
            "Most small businesses have 2–3 tasks they do the same way every week that could be automated "
            "or templated. Identifying these is the first step.",
            "Write down the 3 tasks you dread most — those are your highest-ROI automation targets",
        ),
        (
            LOW_THRESHOLD,
            "high",
            "Create a client onboarding sequence",
            "Sending contracts, welcome info, and access details manually every time is slow and "
            "inconsistent. A standard onboarding sequence runs itself after you set it up once.",
            "An email sequence + Docusign or HelloSign free tier for contracts",
        ),
        (
            MEDIUM_THRESHOLD,
            "medium",
            "Batch and schedule your social content",
            "Posting social media manually one-by-one eats 3–5 hours per week. Batching once a week "
            "and scheduling cuts this to under an hour.",
            "Buffer free tier (10 scheduled posts) or Meta Business Suite (free for FB/Instagram)",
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
