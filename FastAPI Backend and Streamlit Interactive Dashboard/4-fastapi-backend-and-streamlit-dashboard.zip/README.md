# Deliverable 4: FastAPI Backend and Streamlit Interactive Dashboard

Backend API services plus an interactive dashboard for learner inputs, concept management, retention visualization, quiz interaction and progress tracking.

## Architecture
- `app/service.py` - all business logic (storage, retention, quiz, progress). Pure Python and unit-tested.
- `app/main.py` - FastAPI routes (thin wrapper over the service), pydantic validation, 404/422 error mapping.
- `app/llm.py` - Gemini client and offline MockLLM (used automatically when no key or `USE_MOCK_LLM=1`).
- `dashboard/streamlit_app.py` - 4 pages: Progress, Concepts (add/edit notes/log review/delete), Retention (table + forgetting curve chart), Quiz (10 MCQs, submit, feedback).
- Storage: JSON file (`DATA_FILE`, default `data/db.json`), atomic writes with a lock. Swap for a database later without changing routes.

## API
| Method | Path | Purpose |
|---|---|---|
| GET | /health | liveness + which LLM is active |
| POST/GET | /concepts | create / list |
| GET/PATCH/DELETE | /concepts/{id} | read / update / delete |
| POST | /concepts/{id}/reviews | log a review score (0-100) |
| GET | /retention, /retention/{id}, /retention/{id}/curve | retention analysis and curve |
| POST | /quiz/{concept_id} | generate exactly 10 MCQs (answers hidden) |
| POST | /quiz/{quiz_id}/submit | score, feedback, logs a review |
| GET | /progress | totals, at-risk, due today |

## Run
```
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload            # API on :8000 (docs at /docs)
streamlit run dashboard/streamlit_app.py # dashboard on :8501
pytest
```
Set `USE_MOCK_LLM=1` to run without a Gemini key.
