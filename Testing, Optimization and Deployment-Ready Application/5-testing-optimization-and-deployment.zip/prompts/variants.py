"""Quiz prompt variants compared by scripts/prompt_benchmark.py."""

V1_BASIC = """TASK: QUIZ
Topic: {topic}
Create exactly 10 multiple-choice questions.
Return JSON: {{"topic": str, "questions": [{{"question": str, "options": [4 strings], "answer_index": 0-3, "explanation": str}}]}}"""

V2_STRICT = """TASK: QUIZ
Topic: {topic}
Difficulty: medium
Create exactly 10 multiple-choice questions.
Rules: exactly 4 distinct options; exactly one correct answer; no 'all/none of the above'; vary the correct position;
every question needs a one-sentence explanation; no duplicate questions.
Return ONLY JSON: {{"topic": str, "questions": [{{"question": str, "options": [str, str, str, str], "answer_index": 0-3, "explanation": str, "difficulty": "easy|medium|hard"}}]}}"""

VARIANTS = {"v1_basic": V1_BASIC, "v2_strict": V2_STRICT}
