"""
Scoring engine — takes questionnaire answers, returns 0-100 scores per category.
Each category has questions with weighted values. Low score = more automation opportunity.
"""

from dataclasses import dataclass, field

CATEGORIES = ["intake", "follow_up", "scheduling", "reporting", "repetitive"]

CATEGORY_LABELS = {
    "intake": "Lead & Client Intake",
    "follow_up": "Follow-Up & Communication",
    "scheduling": "Scheduling & Appointments",
    "reporting": "Reporting & Data Entry",
    "repetitive": "Repetitive Admin Tasks",
}

# Each question: {id, text, weight, invert}
# invert=True means a higher answer value = lower automation opportunity (already automated)
QUESTIONS: dict[str, list[dict]] = {
    "intake": [
        {
            "id": "intake_1",
            "text": "How do new leads contact you?",
            "weight": 1.5,
            "options": [
                {"label": "They call my personal phone", "value": 0},
                {"label": "Email or contact form", "value": 3},
                {"label": "Automated form with instant acknowledgment", "value": 8},
                {"label": "Fully automated intake with qualification", "value": 10},
            ],
        },
        {
            "id": "intake_2",
            "text": "How long does it take to respond to a new inquiry?",
            "weight": 1.5,
            "options": [
                {"label": "More than a day", "value": 0},
                {"label": "Same day", "value": 3},
                {"label": "Within a few hours", "value": 6},
                {"label": "Automatically within minutes", "value": 10},
            ],
        },
        {
            "id": "intake_3",
            "text": "How do you collect client info (name, budget, timeline)?",
            "weight": 1.0,
            "options": [
                {"label": "Manually during a phone call", "value": 0},
                {"label": "Email back and forth", "value": 2},
                {"label": "A form they fill out", "value": 6},
                {"label": "Automated intake form + CRM entry", "value": 10},
            ],
        },
        {
            "id": "intake_4",
            "text": "Do new leads receive an automated confirmation?",
            "weight": 1.0,
            "options": [
                {"label": "No, I reply manually", "value": 0},
                {"label": "Sometimes", "value": 4},
                {"label": "Yes, always", "value": 10},
            ],
        },
        {
            "id": "intake_5",
            "text": "How do you qualify a lead (right fit, budget, timeline)?",
            "weight": 1.0,
            "options": [
                {"label": "I ask on a call", "value": 0},
                {"label": "I email a list of questions", "value": 3},
                {"label": "Pre-qual form before booking", "value": 8},
                {"label": "Automated scoring and routing", "value": 10},
            ],
        },
    ],
    "follow_up": [
        {
            "id": "follow_1",
            "text": "How do you follow up with leads who didn't respond?",
            "weight": 1.5,
            "options": [
                {"label": "I don't have a system — it's manual", "value": 0},
                {"label": "I remember to check in occasionally", "value": 2},
                {"label": "I have a checklist I work through", "value": 5},
                {"label": "Automated email sequence", "value": 10},
            ],
        },
        {
            "id": "follow_2",
            "text": "Do clients receive updates during a project without you manually sending them?",
            "weight": 1.5,
            "options": [
                {"label": "No, I have to remember to reach out", "value": 0},
                {"label": "I send updates manually when I think of it", "value": 3},
                {"label": "I have a template I send on milestones", "value": 6},
                {"label": "Automated milestone updates", "value": 10},
            ],
        },
        {
            "id": "follow_3",
            "text": "How do you handle review or feedback requests?",
            "weight": 1.0,
            "options": [
                {"label": "I ask in person or forget", "value": 0},
                {"label": "Manual email after project", "value": 3},
                {"label": "Automated post-project email", "value": 10},
            ],
        },
        {
            "id": "follow_4",
            "text": "How many hours a week do you spend on follow-up emails?",
            "weight": 1.0,
            "options": [
                {"label": "5+ hours", "value": 0},
                {"label": "2–4 hours", "value": 3},
                {"label": "Under 2 hours", "value": 7},
                {"label": "Almost none — mostly automated", "value": 10},
            ],
        },
    ],
    "scheduling": [
        {
            "id": "sched_1",
            "text": "How do clients book appointments or calls with you?",
            "weight": 1.5,
            "options": [
                {"label": "Back-and-forth emails or texts", "value": 0},
                {"label": "I share my calendar manually", "value": 3},
                {"label": "Online booking link (Calendly, etc.)", "value": 8},
                {"label": "Embedded booking + automated confirmations", "value": 10},
            ],
        },
        {
            "id": "sched_2",
            "text": "Do clients receive automatic reminders before appointments?",
            "weight": 1.5,
            "options": [
                {"label": "No", "value": 0},
                {"label": "I send them manually", "value": 3},
                {"label": "Yes, automatically", "value": 10},
            ],
        },
        {
            "id": "sched_3",
            "text": "How do you handle rescheduling?",
            "weight": 1.0,
            "options": [
                {"label": "Manual back-and-forth", "value": 0},
                {"label": "They email me, I respond", "value": 3},
                {"label": "Self-service reschedule link", "value": 10},
            ],
        },
        {
            "id": "sched_4",
            "text": "How much time do you spend per week coordinating schedules?",
            "weight": 1.0,
            "options": [
                {"label": "3+ hours", "value": 0},
                {"label": "1–2 hours", "value": 4},
                {"label": "Under 30 minutes", "value": 8},
                {"label": "Almost none", "value": 10},
            ],
        },
    ],
    "reporting": [
        {
            "id": "report_1",
            "text": "How do you track your business performance (revenue, leads, clients)?",
            "weight": 1.5,
            "options": [
                {"label": "I don't track it formally", "value": 0},
                {"label": "Spreadsheet I update manually", "value": 3},
                {"label": "CRM or tool — I enter data myself", "value": 6},
                {"label": "Automatic dashboard or reports", "value": 10},
            ],
        },
        {
            "id": "report_2",
            "text": "How do you create invoices and proposals?",
            "weight": 1.5,
            "options": [
                {"label": "I write them from scratch each time", "value": 0},
                {"label": "Copy/paste from an old document", "value": 3},
                {"label": "Template I fill in", "value": 6},
                {"label": "Auto-generated from a CRM or tool", "value": 10},
            ],
        },
        {
            "id": "report_3",
            "text": "How do you track whether clients have paid?",
            "weight": 1.0,
            "options": [
                {"label": "Manually in my head or a list", "value": 0},
                {"label": "Spreadsheet", "value": 4},
                {"label": "Accounting software with auto-reminders", "value": 10},
            ],
        },
        {
            "id": "report_4",
            "text": "How much time per week on data entry or tracking tasks?",
            "weight": 1.0,
            "options": [
                {"label": "4+ hours", "value": 0},
                {"label": "2–3 hours", "value": 3},
                {"label": "Under 1 hour", "value": 7},
                {"label": "Almost none", "value": 10},
            ],
        },
    ],
    "repetitive": [
        {
            "id": "rep_1",
            "text": "Which tasks do you do the same way every week?",
            "weight": 1.5,
            "options": [
                {"label": "Many — most of my work is manual repetition", "value": 0},
                {"label": "Some tasks repeat but I haven't automated them", "value": 3},
                {"label": "A few things repeat — I have rough systems", "value": 6},
                {"label": "Most repetitive work is automated", "value": 10},
            ],
        },
        {
            "id": "rep_2",
            "text": "How do you handle customer review responses?",
            "weight": 1.0,
            "options": [
                {"label": "I write each one manually", "value": 0},
                {"label": "I have some templates", "value": 5},
                {"label": "Mostly automated or AI-assisted", "value": 10},
            ],
        },
        {
            "id": "rep_3",
            "text": "How do you handle social media posting?",
            "weight": 1.0,
            "options": [
                {"label": "Manually, one at a time, when I remember", "value": 0},
                {"label": "I batch-write posts but post manually", "value": 4},
                {"label": "Scheduled or automated", "value": 10},
            ],
        },
        {
            "id": "rep_4",
            "text": "How do you onboard new clients (contracts, welcome info, access)?",
            "weight": 1.5,
            "options": [
                {"label": "Email everything manually each time", "value": 0},
                {"label": "Template emails I send manually", "value": 4},
                {"label": "Mostly automated onboarding sequence", "value": 10},
            ],
        },
        {
            "id": "rep_5",
            "text": "How many hours/week on tasks you wish you could eliminate?",
            "weight": 1.5,
            "options": [
                {"label": "10+ hours", "value": 0},
                {"label": "5–9 hours", "value": 2},
                {"label": "2–4 hours", "value": 5},
                {"label": "Under 2 hours", "value": 9},
                {"label": "Almost none", "value": 10},
            ],
        },
    ],
}


@dataclass
class CategoryScore:
    key: str
    label: str
    score: float  # 0–100, higher = more automated
    opportunity: float  # 0–100, higher = more opportunity to automate


@dataclass
class AuditScore:
    categories: list[CategoryScore] = field(default_factory=list)
    overall: float = 0.0
    opportunity: float = 0.0


def score_answers(answers: dict[str, int]) -> AuditScore:
    """
    answers: {question_id: option_index}
    Returns AuditScore with per-category and overall scores.
    """
    category_scores: list[CategoryScore] = []

    for cat_key in CATEGORIES:
        questions = QUESTIONS[cat_key]
        total_weight = sum(q["weight"] for q in questions)
        weighted_sum = 0.0

        for q in questions:
            answer_idx = answers.get(q["id"])
            if answer_idx is None:
                # Unanswered — assume worst case
                value = 0
            else:
                options = q["options"]
                value = (
                    options[answer_idx]["value"]
                    if 0 <= answer_idx < len(options)
                    else 0
                )
            weighted_sum += value * q["weight"]

        # Normalize: max possible = 10 * total_weight → scale to 0–100
        max_possible = 10.0 * total_weight
        raw_score = (weighted_sum / max_possible) * 100 if max_possible > 0 else 0
        score = round(min(100, max(0, raw_score)), 1)

        category_scores.append(
            CategoryScore(
                key=cat_key,
                label=CATEGORY_LABELS[cat_key],
                score=score,
                opportunity=round(100 - score, 1),
            )
        )

    overall = round(sum(c.score for c in category_scores) / len(category_scores), 1)

    return AuditScore(
        categories=category_scores,
        overall=overall,
        opportunity=round(100 - overall, 1),
    )
