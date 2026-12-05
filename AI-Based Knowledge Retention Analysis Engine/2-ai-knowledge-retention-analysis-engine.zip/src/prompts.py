import json

SYSTEM = """You are a learning-science assistant that analyses spaced-repetition data.
Use ONLY the metrics supplied. Do not invent topics or numbers.
Recommendations must be specific, actionable, and tailored to the topic's metrics (score trend, retention, stability).
Output ONLY valid JSON."""

TEMPLATE = """TASK: RETENTION
Today: {today}
For every topic below, assess retention risk and give study guidance.

Rules:
- risk_level: one of low, medium, high (consider retention_now, score_trend, reviews).
- forgetting_window_days: number of days until retention drops below 60% (start from baseline, adjust only with reason).
- next_revision_date: ISO date (YYYY-MM-DD), not earlier than today.
- recommendations: 2 to 4 short, actionable strings.

JSON shape:
{{"topics": [{{"topic": str, "risk_level": "low|medium|high", "forgetting_window_days": number,
"next_revision_date": "YYYY-MM-DD", "recommendations": [str]}}]}}

METRICS:
{metrics}
END_METRICS
"""

REPAIR = """Your previous answer was invalid:
{errors}
Return ONLY the corrected JSON for the same task.
"""


def build_prompt(metrics, today):
    slim = [{k: m[k] for k in ("topic", "reviews", "avg_score", "score_trend", "stability_days",
             "days_since_review", "retention_now", "baseline_risk", "forgetting_window_days",
             "next_revision_date")} for m in metrics]
    return TEMPLATE.format(today=today.isoformat(), metrics=json.dumps(slim, indent=1))
