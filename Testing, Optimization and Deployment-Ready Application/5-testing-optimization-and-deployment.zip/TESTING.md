# Testing Plan

## Automated (offline, no API key)
- AI response validators: good/bad fixtures for quiz and retention outputs (`tests/test_ai_validators.py`)
- Smoke-script logic against a local fake server (`tests/test_smoke_script.py`)
- Benchmark harness and pre-deployment checker tests
- Run: `pytest -q`

## Functional (API) - run `scripts/smoke_test.py` after each deploy
Health, create concept, log review, reject invalid score (422), retention, 10-question quiz, submit, progress, cleanup.

## UI checklist (Streamlit, manual)
| Page | Check | Expected |
|---|---|---|
| Concepts | Add concept with empty name | Blocked / error shown |
| Concepts | Add duplicate name (different case) | Error message from API |
| Concepts | Log review with score 0 and 100 | Accepted |
| Retention | No concepts yet | Info message, no crash |
| Retention | Tracked concept selected | Forgetting curve renders and decreases |
| Quiz | Generate quiz | Exactly 10 questions, 4 options each |
| Quiz | Submit with unanswered questions | Counted incorrect, no crash |
| Quiz | Submit twice | Score shown both times, progress increments |
| Progress | After quiz | Quizzes taken and average score update |
| Any | Stop the API | Friendly "Cannot reach API" message |

## AI response validation (manual spot checks with a real key)
Run the benchmark with `--real` and review `sample_failures`. Check that explanations are accurate, distractors are plausible but wrong, and questions stay inside supplied notes.
