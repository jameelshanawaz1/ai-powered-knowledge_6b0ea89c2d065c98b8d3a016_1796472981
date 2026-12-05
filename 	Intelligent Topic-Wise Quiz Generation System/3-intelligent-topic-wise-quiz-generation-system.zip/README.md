# Deliverable 3: Intelligent Topic-Wise Quiz Generation System

Generates **exactly 10 multiple-choice questions per topic** with Gemini, validates every response, and supports knowledge reinforcement.

## Guarantees (enforced by the validator)
- Exactly 10 questions, each with exactly 4 distinct options and one correct `answer_index` (0-3)
- No duplicate questions; non-empty explanation per question
- Correct answers reasonably balanced across A-D (no option used for more than 5 of 10)
- Invalid response -> repair prompt with the exact errors (up to 2 retries) -> clear error if still invalid
- Optional source material: when given, questions must be based only on it

## Knowledge reinforcement
- `score_attempt(quiz, answers)` returns score, per-question feedback, and the missed questions
- `generate_reinforcement_quiz(...)` creates a fresh 10-question quiz focused on the concepts the learner missed (new questions, not repeats)
- `generate_quizzes_for_topics(...)` creates one quiz per topic and isolates failures

## Run
```
pip install -r requirements.txt
python scripts/demo.py            # offline mock LLM
python scripts/demo.py --real     # Gemini (GEMINI_API_KEY in .env)
pytest
```
