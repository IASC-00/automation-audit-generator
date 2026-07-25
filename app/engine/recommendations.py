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


# ── Vertical overlays ─────────────────────────────────────────────────────────
# When an audit's `industry` matches a known vertical, these replace the generic
# RULES for the categories they cover (uncovered categories fall back to generic).
# This is the "templated per vertical" layer. Restaurants & bars is the first
# (beachhead) — and it's where the named agents show up in the audit itself:
# "Jerry" (weekly P&L) under reporting, "Chef Grant" (ordering) under repetitive.
VERTICAL_RULES: dict[str, dict[str, list[tuple]]] = {
    "restaurant": {
        "intake": [
            (
                LOW_THRESHOLD,
                "high",
                "Put reservations & waitlist on autopilot",
                "Guests who can't book in two taps go elsewhere. Online reservations + a waitlist take "
                "bookings 24/7, confirm instantly, and seat walk-ins in order — no host chained to the phone.",
                "OpenTable, Resy, or a Google Reservations + waitlist link",
            ),
            (
                LOW_THRESHOLD,
                "high",
                "Capture online-ordering & catering leads automatically",
                "Every catering or large-party inquiry that sits in an inbox overnight is a booking at risk. "
                "An intake form routes it to the right person with the details already filled in.",
                "A branded form (Typeform/JotForm) → email + your POS or CRM",
            ),
            (
                MEDIUM_THRESHOLD,
                "medium",
                "Pre-qualify catering & event inquiries",
                "A short form (date, headcount, budget) separates serious event leads from tire-kickers "
                "before anyone picks up the phone.",
                "A short intake form ahead of the callback",
            ),
        ],
        "follow_up": [
            (
                LOW_THRESHOLD,
                "high",
                "Automate guest review responses",
                "Reviews left unanswered cost you future covers. An assisted flow drafts an on-brand reply "
                "to every Google/Yelp review in seconds — you approve, it posts.",
                "Your review inbox + a human-approved assisted reply step",
            ),
            (
                LOW_THRESHOLD,
                "high",
                "Win back lapsed regulars",
                "Regulars quietly stop coming and nobody notices. An automatic 'we miss you' offer to guests "
                "who haven't visited in ~60 days brings a measurable share back.",
                "A loyalty/POS list → a scheduled win-back email or text",
            ),
            (
                MEDIUM_THRESHOLD,
                "medium",
                "Ask for the review at the right moment",
                "A prompt right after a great visit — not a week later — is what turns a happy guest into a "
                "5-star review.",
                "A same-night text/email after the check closes",
            ),
        ],
        "scheduling": [
            (
                LOW_THRESHOLD,
                "high",
                "Automate staff scheduling & shift reminders",
                "Building the schedule by hand every week and chasing no-shows burns manager hours. A "
                "scheduling tool posts shifts, handles swaps, and reminds staff automatically.",
                "7shifts, Homebase (free tier), or When I Work",
            ),
            (
                LOW_THRESHOLD,
                "high",
                "Send automatic booking reminders",
                "No-show tables cost real money. Automatic confirmation + reminder texts cut reservation "
                "no-shows sharply.",
                "Built into OpenTable/Resy, or a Twilio SMS step",
            ),
            (
                MEDIUM_THRESHOLD,
                "medium",
                "Let guests self-manage reservations",
                "Self-service change/cancel links free the host stand from phone tag and keep the book accurate.",
                "Reservation-platform self-service links",
            ),
        ],
        "reporting": [
            (
                LOW_THRESHOLD,
                "high",
                "Stand up an automated weekly P&L (“Jerry”)",
                "Most operators fly blind between accountant visits. A weekly P&L that pulls sales, labor, and "
                "cost data into your inbox every Monday — and flags when labor ran high — is the single "
                "highest-value report you can automate.",
                "POS + payroll data → a scheduled weekly summary (the “Jerry” role)",
            ),
            (
                LOW_THRESHOLD,
                "high",
                "Automate supplier invoices & payment tracking",
                "Hand-keying invoices and chasing what's owed eats back-office hours and hides errors. Pulling "
                "invoices into one place with payment reminders recovers time and catches overcharges.",
                "Wave/FreshBooks free tier, or an invoice-capture step",
            ),
            (
                MEDIUM_THRESHOLD,
                "medium",
                "Track food & labor cost % automatically",
                "Cost percentages you calculate by hand once a month are already stale. A running number "
                "tells you which days and items are bleeding margin.",
                "A POS export → a cost-tracking sheet updated automatically",
            ),
        ],
        "repetitive": [
            (
                LOW_THRESHOLD,
                "high",
                "Automate ordering from covers & inventory (“Chef Grant”)",
                "Ordering off gut feel over- and under-buys. An assistant that reads last night's covers, "
                "current inventory, and market prices proposes today's order for you to approve — less waste, "
                "fewer 86'd items.",
                "Inventory + POS covers + supplier prices → a proposed daily order (the “Chef Grant” role)",
            ),
            (
                LOW_THRESHOLD,
                "high",
                "Cut manual inventory counts",
                "Counting stock on a clipboard is slow and error-prone. A lightweight inventory step keeps "
                "counts current and warns before you run out.",
                "MarketMan, a POS inventory module, or a structured count sheet",
            ),
            (
                MEDIUM_THRESHOLD,
                "medium",
                "Batch and schedule your social posts",
                "Posting the specials one plate at a time eats hours. Batching a week of posts and scheduling "
                "them takes it to under an hour.",
                "Buffer free tier or Meta Business Suite (free for FB/Instagram)",
            ),
        ],
    },
}

# Industry strings (free-text from the form) → canonical vertical key.
VERTICAL_ALIASES = {
    "restaurant": "restaurant",
    "restaurants": "restaurant",
    "bar": "restaurant",
    "bars": "restaurant",
    "restaurant_bar": "restaurant",
    "restaurants_and_bars": "restaurant",
    "restaurants & bars": "restaurant",
}


def _rules_for(industry: str) -> dict[str, list[tuple]]:
    """Generic RULES with any matching vertical overlay merged on top (per category)."""
    key = VERTICAL_ALIASES.get((industry or "").strip().lower())
    if key and key in VERTICAL_RULES:
        return {**RULES, **VERTICAL_RULES[key]}
    return RULES


def get_recommendations(
    category_scores: list[CategoryScore], industry: str = "generic"
) -> dict[str, list[dict]]:
    """
    Returns {category_key: [recommendation_dicts]} for categories scoring below thresholds.
    Only returns recommendations for categories with real opportunity. When `industry`
    matches a known vertical (e.g. restaurants & bars), vertical-specific recommendations
    replace the generic ones for the covered categories.
    """
    rules = _rules_for(industry)
    result: dict[str, list[dict]] = {}

    for cat in category_scores:
        recs = []
        for threshold, priority, title, desc, tool_hint in rules.get(cat.key, []):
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
