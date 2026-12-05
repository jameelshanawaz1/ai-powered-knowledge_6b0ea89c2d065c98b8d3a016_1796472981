import re
from collections import Counter

N_QUESTIONS = 10
MAX_SAME_POSITION = 5


def _norm(s):
    return re.sub(r"\W+", " ", str(s).lower()).strip()


def validate_quiz(data, n=N_QUESTIONS):
    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        return ["root must be an object with a 'questions' list"]
    qs, errs = data["questions"], []
    if len(qs) != n:
        errs.append(f"must contain exactly {n} questions, got {len(qs)}")
    seen, positions = set(), Counter()
    for i, q in enumerate(qs, 1):
        p = f"Q{i}: "
        if not isinstance(q, dict):
            errs.append(p + "not an object"); continue
        text = q.get("question")
        if not isinstance(text, str) or len(text.strip()) < 5:
            errs.append(p + "missing question text")
        elif _norm(text) in seen:
            errs.append(p + "duplicate question")
        else:
            seen.add(_norm(text))
        opts = q.get("options")
        if not isinstance(opts, list) or len(opts) != 4 or not all(isinstance(o, str) and o.strip() for o in opts):
            errs.append(p + "must have exactly 4 non-empty options")
        elif len({_norm(o) for o in opts}) != 4:
            errs.append(p + "options must be distinct")
        elif any(re.search(r"(all|none) of the above", o, re.I) for o in opts):
            errs.append(p + "'all/none of the above' not allowed")
        idx = q.get("answer_index")
        if isinstance(idx, bool) or not isinstance(idx, int) or not 0 <= idx <= 3:
            errs.append(p + "answer_index must be an integer 0-3")
        else:
            positions[idx] += 1
        if not isinstance(q.get("explanation"), str) or not q["explanation"].strip():
            errs.append(p + "missing explanation")
    if positions and max(positions.values()) > MAX_SAME_POSITION:
        errs.append(f"correct answer is in the same position for more than {MAX_SAME_POSITION} questions")
    return errs
