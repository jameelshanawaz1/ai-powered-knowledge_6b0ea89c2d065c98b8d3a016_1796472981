import json
import re
import uuid
from datetime import datetime, timezone
from .prompts import SYSTEM, REPAIR, build_prompt
from .validator import validate_quiz, N_QUESTIONS


class QuizGenerationError(Exception):
    pass


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "topic"


def generate_quiz(client, topic, difficulty="medium", source=None, focus_concepts=None, max_repairs=2):
    topic = " ".join(str(topic).split())
    if not topic:
        raise ValueError("topic is required")
    if difficulty not in ("easy", "medium", "hard"):
        raise ValueError("difficulty must be easy, medium or hard")
    base = build_prompt(topic, N_QUESTIONS, difficulty, source, focus_concepts)
    prompt, data, errs = base, None, []
    for attempt in range(1, max_repairs + 2):
        try:
            data = client.generate_json(prompt, system=SYSTEM)
            errs = validate_quiz(data)
        except Exception as e:
            data, errs = None, [f"call/parse failure: {e}"]
        if not errs:
            qs = [{"id": f"{_slug(topic)}-q{i}", "question": q["question"].strip(),
                   "options": [o.strip() for o in q["options"]], "answer_index": q["answer_index"],
                   "explanation": q["explanation"].strip(), "difficulty": q.get("difficulty", difficulty)}
                  for i, q in enumerate(data["questions"], 1)]
            return {"quiz_id": str(uuid.uuid4()), "topic": topic, "difficulty": difficulty,
                    "created_at": datetime.now(timezone.utc).isoformat(), "attempts_needed": attempt,
                    "questions": qs}
        prompt = base + "\n" + REPAIR.format(errors="\n".join(f"- {e}" for e in errs), n=N_QUESTIONS)
    raise QuizGenerationError("; ".join(errs))


def generate_quizzes_for_topics(client, topics, sources=None, difficulty="medium"):
    sources = sources or {}
    quizzes, errors = [], []
    for t in topics:
        try:
            quizzes.append(generate_quiz(client, t, difficulty, sources.get(t)))
        except Exception as e:
            errors.append({"topic": t, "error": str(e)})
    return {"quizzes": quizzes, "errors": errors}


def score_attempt(quiz, answers):
    """answers: list of 10 ints (0-3) or None for unanswered."""
    qs = quiz["questions"]
    if len(answers) != len(qs):
        raise ValueError(f"expected {len(qs)} answers, got {len(answers)}")
    feedback, missed, correct = [], [], 0
    for q, a in zip(qs, answers):
        if a is not None and (isinstance(a, bool) or not isinstance(a, int) or not 0 <= a <= 3):
            raise ValueError("answers must be integers 0-3 or None")
        ok = a == q["answer_index"]
        correct += ok
        feedback.append({"id": q["id"], "correct": ok, "your_answer": a, "right_answer": q["answer_index"],
                         "explanation": q["explanation"]})
        if not ok:
            missed.append(q)
    n = len(qs)
    pct = round(100 * correct / n, 1)
    level = "strong" if pct >= 80 else "developing" if pct >= 50 else "needs reinforcement"
    return {"quiz_id": quiz["quiz_id"], "topic": quiz["topic"], "correct": correct, "total": n,
            "score_percent": pct, "level": level, "feedback": feedback, "missed": missed}


def generate_reinforcement_quiz(client, quiz, result, source=None, max_repairs=2):
    """New 10-question quiz targeting the concepts the learner missed."""
    concepts = [m["question"] for m in result["missed"]]
    if not concepts:
        return None
    harder = "hard" if result["score_percent"] >= 80 else quiz["difficulty"]
    new = generate_quiz(client, quiz["topic"], harder, source, concepts, max_repairs)
    old = {" ".join(q["question"].lower().split()) for q in quiz["questions"]}
    new["reinforces"] = quiz["quiz_id"]
    new["repeated_questions"] = sum(" ".join(q["question"].lower().split()) in old for q in new["questions"])
    return new
