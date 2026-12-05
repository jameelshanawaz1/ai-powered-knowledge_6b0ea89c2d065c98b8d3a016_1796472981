import json
import math
import os
import re
import threading
import uuid
from datetime import date, datetime, timedelta, timezone

DATA_FILE = os.getenv("DATA_FILE", "data/db.json")
_lock = threading.RLock()
FORGET, REVISE = 0.60, 0.85


class NotFound(Exception):
    pass


class Invalid(Exception):
    pass


# ---------- storage ----------
def _load():
    if not os.path.exists(DATA_FILE):
        return {"concepts": {}, "reviews": [], "quizzes": {}, "attempts": []}
    with open(DATA_FILE) as f:
        return json.load(f)


def _save(db):
    os.makedirs(os.path.dirname(DATA_FILE) or ".", exist_ok=True)
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(db, f, indent=1)
    os.replace(tmp, DATA_FILE)


# ---------- concepts ----------
def add_concept(name, notes=""):
    name = " ".join(str(name).split())
    if not name:
        raise Invalid("name is required")
    with _lock:
        db = _load()
        if any(c["name"].lower() == name.lower() for c in db["concepts"].values()):
            raise Invalid(f"concept {name!r} already exists")
        cid = uuid.uuid4().hex[:8]
        db["concepts"][cid] = {"id": cid, "name": name, "notes": notes or "",
                               "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        _save(db)
        return db["concepts"][cid]


def list_concepts():
    with _lock:
        return list(_load()["concepts"].values())


def get_concept(cid):
    c = _load()["concepts"].get(cid)
    if not c:
        raise NotFound(f"concept {cid} not found")
    return c


def update_concept(cid, name=None, notes=None):
    with _lock:
        db = _load()
        c = db["concepts"].get(cid)
        if not c:
            raise NotFound(f"concept {cid} not found")
        if name is not None:
            name = " ".join(name.split())
            if not name:
                raise Invalid("name cannot be empty")
            c["name"] = name
        if notes is not None:
            c["notes"] = notes
        _save(db)
        return c


def delete_concept(cid):
    with _lock:
        db = _load()
        if cid not in db["concepts"]:
            raise NotFound(f"concept {cid} not found")
        del db["concepts"][cid]
        db["reviews"] = [r for r in db["reviews"] if r["concept_id"] != cid]
        db["quizzes"] = {k: v for k, v in db["quizzes"].items() if v["concept_id"] != cid}
        db["attempts"] = [a for a in db["attempts"] if a["concept_id"] != cid]
        _save(db)


# ---------- reviews & retention ----------
def add_review(cid, score, on=None):
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
        raise Invalid("score must be a number between 0 and 100")
    on = on or date.today().isoformat()
    try:
        d = date.fromisoformat(on)
    except ValueError:
        raise Invalid("date must be YYYY-MM-DD")
    if d > date.today():
        raise Invalid("date cannot be in the future")
    with _lock:
        db = _load()
        if cid not in db["concepts"]:
            raise NotFound(f"concept {cid} not found")
        r = {"concept_id": cid, "date": on, "score": float(score)}
        db["reviews"].append(r)
        _save(db)
        return r


def _stability(reviews):
    s, prev = 1.0, None
    for r in reviews:
        if prev is None:
            s = 0.5 + r["score"] / 100
        else:
            gap = max((date.fromisoformat(r["date"]) - date.fromisoformat(prev["date"])).days, 0)
            s = s * (1 + r["score"] / 100 * (1 + min(gap / max(s, .1), 2) * .5)) if r["score"] >= 60 else max(.5, s * .5)
        prev = r
    return s


def retention_for(cid, today=None):
    today = today or date.today()
    with _lock:
        db = _load()
    c = db["concepts"].get(cid)
    if not c:
        raise NotFound(f"concept {cid} not found")
    rs = sorted([r for r in db["reviews"] if r["concept_id"] == cid], key=lambda r: r["date"])
    base = {"concept_id": cid, "name": c["name"], "reviews": len(rs)}
    if not rs:
        return {**base, "status": "not_started", "retention": None, "risk": "unknown",
                "next_revision_date": today.isoformat(), "forgetting_window_days": None, "stability_days": None}
    s = _stability(rs)
    last = date.fromisoformat(rs[-1]["date"])
    t = (today - last).days
    ret = math.exp(-t / s)
    risk = "low" if ret >= REVISE else "medium" if ret >= FORGET else "high"
    return {**base, "status": "tracked", "retention": round(ret, 3), "risk": risk,
            "stability_days": round(s, 2), "last_review": rs[-1]["date"],
            "forgetting_window_days": max(0.0, round(-s * math.log(FORGET) - t, 1)),
            "next_revision_date": max(today, last + timedelta(days=math.ceil(-s * math.log(REVISE)))).isoformat()}


def retention_overview(today=None):
    rows = [retention_for(c["id"], today) for c in list_concepts()]
    order = {"high": 0, "medium": 1, "low": 2, "unknown": 3}
    return sorted(rows, key=lambda r: (order[r["risk"]], r["retention"] if r["retention"] is not None else 2))


def retention_curve(cid, days=30, today=None):
    info = retention_for(cid, today)
    if info["status"] != "tracked":
        return {"concept_id": cid, "points": []}
    s, t0 = info["stability_days"], (today or date.today()) - date.fromisoformat(info["last_review"])
    start = t0.days
    return {"concept_id": cid, "name": info["name"], "points": [
        {"day": d, "retention": round(math.exp(-(start + d) / s), 3)} for d in range(0, days + 1)]}


# ---------- quiz ----------
N_Q = 10


def validate_quiz(data):
    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        return ["root must contain a 'questions' list"]
    errs, qs, seen = [], data["questions"], set()
    if len(qs) != N_Q:
        errs.append(f"need exactly {N_Q} questions, got {len(qs)}")
    for i, q in enumerate(qs, 1):
        if not isinstance(q, dict):
            errs.append(f"Q{i}: not an object"); continue
        key = re.sub(r"\W+", " ", str(q.get("question", "")).lower()).strip()
        if len(key) < 5 or key in seen:
            errs.append(f"Q{i}: missing or duplicate question")
        seen.add(key)
        o = q.get("options")
        if not isinstance(o, list) or len(o) != 4 or len(set(map(str, o))) != 4:
            errs.append(f"Q{i}: need 4 distinct options")
        a = q.get("answer_index")
        if isinstance(a, bool) or not isinstance(a, int) or not 0 <= a <= 3:
            errs.append(f"Q{i}: answer_index must be 0-3")
        if not str(q.get("explanation", "")).strip():
            errs.append(f"Q{i}: missing explanation")
    return errs


def generate_quiz(client, cid):
    from .llm import SYSTEM_QUIZ
    c = get_concept(cid)
    base = (f"TASK: QUIZ\nTopic: {c['name']}\nDifficulty: medium\nCreate exactly {N_Q} multiple-choice questions.\n"
            'JSON: {"topic": str, "questions": [{"question": str, "options": [4 strings], "answer_index": 0-3, '
            '"explanation": str, "difficulty": str}]}\n')
    if c["notes"].strip():
        base += f"SOURCE MATERIAL:\n<<<\n{c['notes'].strip()}\n>>>\n"
    prompt, errs = base, []
    for _ in range(3):
        try:
            data = client.generate_json(prompt, system=SYSTEM_QUIZ)
            errs = validate_quiz(data)
        except Exception as e:
            errs = [f"call/parse failure: {e}"]
        if not errs:
            break
        prompt = base + "\nPrevious answer invalid:\n" + "\n".join(f"- {e}" for e in errs)
    else:
        raise Invalid("quiz generation failed: " + "; ".join(errs[:3]))
    qid = uuid.uuid4().hex[:10]
    quiz = {"quiz_id": qid, "concept_id": cid, "topic": c["name"], "questions": [
        {"question": q["question"], "options": q["options"], "answer_index": q["answer_index"],
         "explanation": q["explanation"]} for q in data["questions"]]}
    with _lock:
        db = _load(); db["quizzes"][qid] = quiz; _save(db)
    return public_quiz(quiz)


def public_quiz(quiz):
    return {"quiz_id": quiz["quiz_id"], "concept_id": quiz["concept_id"], "topic": quiz["topic"],
            "questions": [{"question": q["question"], "options": q["options"]} for q in quiz["questions"]]}


def submit_quiz(qid, answers):
    with _lock:
        db = _load()
        quiz = db["quizzes"].get(qid)
        if not quiz:
            raise NotFound(f"quiz {qid} not found")
        if not isinstance(answers, list) or len(answers) != len(quiz["questions"]):
            raise Invalid(f"answers must be a list of {len(quiz['questions'])} items")
        results, correct = [], 0
        for q, a in zip(quiz["questions"], answers):
            if a is not None and (isinstance(a, bool) or not isinstance(a, int) or not 0 <= a <= 3):
                raise Invalid("answers must be integers 0-3 or null")
            ok = a == q["answer_index"]
            correct += ok
            results.append({"correct": ok, "your_answer": a, "right_answer": q["answer_index"],
                            "explanation": q["explanation"]})
        pct = round(100 * correct / len(results), 1)
        db["attempts"].append({"quiz_id": qid, "concept_id": quiz["concept_id"], "score": pct,
                               "date": date.today().isoformat()})
        db["reviews"].append({"concept_id": quiz["concept_id"], "date": date.today().isoformat(), "score": pct})
        _save(db)
        return {"quiz_id": qid, "correct": correct, "total": len(results), "score_percent": pct, "results": results}


# ---------- progress ----------
def progress():
    with _lock:
        db = _load()
    overview = retention_overview()
    att = db["attempts"]
    return {"concepts": len(db["concepts"]), "reviews": len(db["reviews"]), "quizzes_taken": len(att),
            "average_quiz_score": round(sum(a["score"] for a in att) / len(att), 1) if att else None,
            "at_risk": [r["name"] for r in overview if r["risk"] == "high"],
            "due_today": [r["name"] for r in overview if r["status"] == "tracked" and r["next_revision_date"] <= date.today().isoformat()],
            "recent_attempts": att[-5:][::-1]}
