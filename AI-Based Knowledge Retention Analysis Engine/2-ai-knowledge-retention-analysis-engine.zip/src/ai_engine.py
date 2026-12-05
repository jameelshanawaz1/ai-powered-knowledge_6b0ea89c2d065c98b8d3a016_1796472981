import json
from datetime import date, datetime, timedelta
from .analysis import analyze_topics
from .prompts import SYSTEM, REPAIR, build_prompt
from .validation import validate_learner_data

RISKS = {"low", "medium", "high"}

BASELINE_RECS = {
    "high": ["Review this topic today using active recall", "Revisit the questions you answered incorrectly"],
    "medium": ["Schedule a short recall session before the revision date", "Practise with mixed questions"],
    "low": ["Keep to the current schedule", "Try one harder application question"],
}


def validate_ai_response(data, topics, today):
    if not isinstance(data, dict) or not isinstance(data.get("topics"), list):
        return ["root must be an object with a 'topics' list"]
    errs, known, seen = [], set(topics), set()
    for i, t in enumerate(data["topics"], 1):
        p = f"topics[{i}]: "
        if not isinstance(t, dict):
            errs.append(p + "not an object"); continue
        name = t.get("topic")
        if name not in known:
            errs.append(p + f"unknown topic {name!r}")
        seen.add(name)
        if t.get("risk_level") not in RISKS:
            errs.append(p + "risk_level must be low/medium/high")
        w = t.get("forgetting_window_days")
        if isinstance(w, bool) or not isinstance(w, (int, float)) or w < 0 or w > 3650:
            errs.append(p + "forgetting_window_days must be a number 0-3650")
        try:
            if datetime.strptime(str(t.get("next_revision_date")), "%Y-%m-%d").date() < today:
                errs.append(p + "next_revision_date is in the past")
        except ValueError:
            errs.append(p + "next_revision_date must be YYYY-MM-DD")
        recs = t.get("recommendations")
        if not isinstance(recs, list) or not 2 <= len(recs) <= 4 or not all(isinstance(r, str) and r.strip() for r in recs):
            errs.append(p + "recommendations must be 2-4 non-empty strings")
    for m in known - seen:
        errs.append(f"missing topic {m!r}")
    return errs


class RetentionEngine:
    def __init__(self, client=None, max_repairs=1):
        self.client = client
        self.max_repairs = max_repairs

    def run(self, records, today=None):
        today = today or date.today()
        clean, issues = validate_learner_data(records, today)
        if not clean:
            return {"as_of": today.isoformat(), "topics": [], "data_issues": issues,
                    "summary": {}, "ai_status": "no valid data"}
        metrics = analyze_topics(clean, today)
        ai, status = self._ask_ai(metrics, today)
        results = []
        for m in metrics:
            a = ai.get(m["topic"])
            base = {k: m[k] for k in ("topic", "retention_now", "stability_days", "avg_score", "score_trend",
                                      "last_review", "forgetting_window_date")}
            if a:
                base.update(risk_level=a["risk_level"], forgetting_window_days=float(a["forgetting_window_days"]),
                            next_revision_date=a["next_revision_date"], recommendations=a["recommendations"], source="ai")
            else:
                base.update(risk_level=m["baseline_risk"], forgetting_window_days=m["forgetting_window_days"],
                            next_revision_date=m["next_revision_date"],
                            recommendations=BASELINE_RECS[m["baseline_risk"]], source="baseline")
            results.append(base)
        order = {"high": 0, "medium": 1, "low": 2}
        results.sort(key=lambda r: (order[r["risk_level"]], r["retention_now"]))
        summary = {k: sum(r["risk_level"] == k for r in results) for k in ("high", "medium", "low")}
        return {"as_of": today.isoformat(), "topics": results, "data_issues": issues,
                "summary": summary, "ai_status": status}

    def _ask_ai(self, metrics, today):
        if self.client is None:
            return {}, "AI disabled; baseline used"
        names = [m["topic"] for m in metrics]
        base = build_prompt(metrics, today)
        prompt, errs = base, []
        for attempt in range(self.max_repairs + 1):
            try:
                data = self.client.generate_json(prompt, system=SYSTEM)
                errs = validate_ai_response(data, names, today)
            except Exception as e:
                data, errs = None, [f"call/parse failure: {e}"]
            if not errs:
                return {t["topic"]: t for t in data["topics"]}, f"ok (attempts: {attempt + 1})"
            prompt = base + "\n" + REPAIR.format(errors="\n".join(f"- {e}" for e in errs))
        return {}, "AI invalid; baseline used: " + "; ".join(errs[:3])
