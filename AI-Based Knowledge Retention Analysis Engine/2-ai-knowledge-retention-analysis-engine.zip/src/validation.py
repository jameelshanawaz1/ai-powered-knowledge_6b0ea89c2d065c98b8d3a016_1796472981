from datetime import date, datetime


def validate_learner_data(records, today=None):
    """Returns (clean_records, issues). Bad rows are skipped and reported."""
    today = today or date.today()
    clean, issues, seen = [], [], set()
    if not isinstance(records, list):
        return [], ["input must be a list of records"]
    for i, r in enumerate(records, 1):
        p = f"row {i}: "
        if not isinstance(r, dict):
            issues.append(p + "not an object"); continue
        topic = " ".join(str(r.get("topic", "")).split())
        if not topic:
            issues.append(p + "missing topic"); continue
        try:
            d = datetime.strptime(str(r.get("date")), "%Y-%m-%d").date()
        except ValueError:
            issues.append(p + f"invalid date {r.get('date')!r} (use YYYY-MM-DD)"); continue
        if d > today:
            issues.append(p + "date is in the future"); continue
        try:
            score = float(r.get("score"))
        except (TypeError, ValueError):
            issues.append(p + "score missing or not numeric"); continue
        if not 0 <= score <= 100:
            issues.append(p + f"score {score} outside 0-100"); continue
        minutes = r.get("minutes")
        if minutes is not None:
            try:
                minutes = float(minutes)
                if minutes < 0: raise ValueError
            except (TypeError, ValueError):
                issues.append(p + "minutes ignored (invalid)"); minutes = None
        key = (topic.lower(), d, score)
        if key in seen:
            issues.append(p + "duplicate record removed"); continue
        seen.add(key)
        clean.append({"topic": topic, "date": d, "score": score, "minutes": minutes})
    return clean, issues
