"""Validators for AI responses used across the application."""
import re
from datetime import datetime

RISKS = {"low", "medium", "high"}


def _norm(s):
    return re.sub(r"\W+", " ", str(s).lower()).strip()


def validate_quiz_response(data, n=10):
    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        return ["root must be an object with a 'questions' list"]
    errs, qs, seen = [], data["questions"], set()
    if len(qs) != n:
        errs.append(f"expected exactly {n} questions, got {len(qs)}")
    for i, q in enumerate(qs, 1):
        p = f"Q{i}: "
        if not isinstance(q, dict):
            errs.append(p + "not an object"); continue
        t = _norm(q.get("question", ""))
        if len(t) < 5:
            errs.append(p + "missing question text")
        elif t in seen:
            errs.append(p + "duplicate question")
        seen.add(t)
        o = q.get("options")
        if not isinstance(o, list) or len(o) != 4 or not all(isinstance(x, str) and x.strip() for x in o):
            errs.append(p + "need exactly 4 non-empty options")
        elif len({_norm(x) for x in o}) != 4:
            errs.append(p + "options must be distinct")
        a = q.get("answer_index")
        if isinstance(a, bool) or not isinstance(a, int) or not 0 <= a <= 3:
            errs.append(p + "answer_index must be an integer 0-3")
        if not str(q.get("explanation", "")).strip():
            errs.append(p + "missing explanation")
    return errs


def validate_retention_response(data, topics, today):
    if not isinstance(data, dict) or not isinstance(data.get("topics"), list):
        return ["root must be an object with a 'topics' list"]
    errs, seen = [], set()
    for i, t in enumerate(data["topics"], 1):
        p = f"topics[{i}]: "
        if not isinstance(t, dict):
            errs.append(p + "not an object"); continue
        if t.get("topic") not in topics:
            errs.append(p + f"unknown topic {t.get('topic')!r}")
        seen.add(t.get("topic"))
        if t.get("risk_level") not in RISKS:
            errs.append(p + "risk_level must be low/medium/high")
        w = t.get("forgetting_window_days")
        if isinstance(w, bool) or not isinstance(w, (int, float)) or not 0 <= w <= 3650:
            errs.append(p + "forgetting_window_days must be a number 0-3650")
        try:
            if datetime.strptime(str(t.get("next_revision_date")), "%Y-%m-%d").date() < today:
                errs.append(p + "next_revision_date is in the past")
        except ValueError:
            errs.append(p + "next_revision_date must be YYYY-MM-DD")
        r = t.get("recommendations")
        if not isinstance(r, list) or not 2 <= len(r) <= 4 or not all(isinstance(x, str) and x.strip() for x in r):
            errs.append(p + "recommendations must be 2-4 non-empty strings")
    for m in set(topics) - seen:
        errs.append(f"missing topic {m!r}")
    return errs
