import math
from collections import defaultdict
from datetime import date, timedelta

PASS = 60.0
FORGET_LEVEL, REVISE_LEVEL = 0.60, 0.85


def stability(reviews):
    s = 1.0
    prev = None
    for r in reviews:
        if prev is None:
            s = 1.0 * (0.5 + r["score"] / 100)
        else:
            gap = max((r["date"] - prev["date"]).days, 0)
            if r["score"] >= PASS:
                s *= 1 + (r["score"] / 100) * (1 + min(gap / max(s, 0.1), 2) * 0.5)
            else:
                s = max(0.5, s * 0.5)
        prev = r
    return s


def risk_from(r):
    return "low" if r >= REVISE_LEVEL else "medium" if r >= FORGET_LEVEL else "high"


def analyze_topics(records, today=None):
    today = today or date.today()
    by = defaultdict(list)
    for r in records:
        by[r["topic"]].append(r)
    out = []
    for topic, rs in sorted(by.items()):
        rs.sort(key=lambda x: x["date"])
        s = stability(rs)
        last = rs[-1]
        t = (today - last["date"]).days
        ret = math.exp(-t / s)
        window_days = max(0, round(-s * math.log(FORGET_LEVEL) - t, 1))
        revise_days = -s * math.log(REVISE_LEVEL)
        scores = [x["score"] for x in rs]
        trend = round(scores[-1] - scores[0], 1) if len(scores) > 1 else 0.0
        out.append({
            "topic": topic, "reviews": len(rs), "last_review": last["date"].isoformat(),
            "avg_score": round(sum(scores) / len(scores), 1), "score_trend": trend,
            "stability_days": round(s, 2), "days_since_review": t,
            "retention_now": round(ret, 3), "baseline_risk": risk_from(ret),
            "forgetting_window_days": window_days,
            "forgetting_window_date": (today + timedelta(days=window_days)).isoformat(),
            "next_revision_date": max(today, last["date"] + timedelta(days=math.ceil(revise_days))).isoformat(),
        })
    return out
