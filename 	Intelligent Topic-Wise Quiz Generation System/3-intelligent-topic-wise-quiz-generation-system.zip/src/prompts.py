SYSTEM = """You are an expert assessment designer.
Write clear multiple-choice questions with exactly 4 options and exactly one correct answer.
Distractors must be plausible but unambiguously wrong. Never use 'all of the above' or 'none of the above'.
Vary the position of the correct answer. If source material is provided, use ONLY it.
Output ONLY valid JSON."""

TEMPLATE = """TASK: QUIZ
Topic: {topic}
Difficulty: {difficulty}
{focus}
Create exactly {n} multiple-choice questions.

JSON shape:
{{"topic": str, "questions": [{{"question": str, "options": [str, str, str, str],
"answer_index": 0-3, "explanation": str, "difficulty": "easy|medium|hard"}}]}}
{source_block}"""

REPAIR = """Your previous response was invalid:
{errors}
Return ONLY the full corrected JSON with exactly {n} multiple-choice questions.
"""


def build_prompt(topic, n=10, difficulty="medium", source=None, focus_concepts=None):
    focus = ""
    if focus_concepts:
        focus = ("The learner previously missed these concepts; write NEW questions (not repeats) that test them "
                 "from different angles:\n- " + "\n- ".join(focus_concepts) + "\n")
    block = f"\nSOURCE MATERIAL:\n<<<\n{source.strip()}\n>>>\n" if source and source.strip() else ""
    return TEMPLATE.format(topic=topic, difficulty=difficulty, n=n, focus=focus, source_block=block)
