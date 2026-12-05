# Deliverable 5: Testing, Optimization and Deployment-Ready Application

Everything needed to test, tune and ship the Knowledge Retention application (the API + dashboard from Deliverable 4, plus the AI engines from Deliverables 2 and 3). Copy this folder's contents into the project root, or keep it as the QA/DevOps layer.

## Contents
| Area | Files |
|---|---|
| AI response validation | `src/ai_validators.py`, `tests/test_ai_validators.py` |
| Functional testing | `TESTING.md` (test plan + UI checklist), `scripts/smoke_test.py`, `tests/test_smoke_script.py` |
| Prompt optimization | `prompts/variants.py`, `scripts/prompt_benchmark.py`, `OPTIMIZATION.md` |
| Deployment | `Dockerfile.api`, `Dockerfile.dashboard`, `docker-compose.yml`, `.dockerignore`, `.env.example`, `DEPLOYMENT.md`, `Makefile`, `.github/workflows/ci.yml`, `scripts/predeploy_check.py` |

## Quick start
```
pip install -r requirements.txt
pytest                                   # offline tests
python scripts/prompt_benchmark.py       # mock; add --real for Gemini
python scripts/predeploy_check.py        # config + secret scan
docker compose up --build                # API :8000, dashboard :8501 (needs the app code from Deliverable 4)
python scripts/smoke_test.py --url http://localhost:8000
```
Docker files assume the project layout from Deliverable 4 (`app/`, `dashboard/`).
