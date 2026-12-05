# Deliverable 1: Gemini API and Development Environment Setup

Configure the Python environment, install dependencies, manage the Gemini API key securely, and verify connectivity with Google's Gemini AI.

## Steps
1. `python -m venv .venv && source .venv/bin/activate` (Windows: `.venv\Scripts\activate`)
2. `pip install -r requirements.txt`
3. `cp .env.example .env`, then paste your key from https://aistudio.google.com/apikey into `.env`
4. `python scripts/verify_env.py` - checks Python version, packages, .env, key format, .gitignore safety
5. `python scripts/health_check.py` - live calls: text, JSON, embeddings, error handling; writes `reports/connectivity_report.json`
6. `pytest` - offline unit tests (mocked)

## Security
- The key lives only in `.env` (git-ignored). Never commit it.
- `verify_env.py` fails if `.env` is not covered by `.gitignore`.
- Logs and reports never print the key (masked as `AIza...xxxx`).

## Layout
- `src/config.py` settings loader + key masking
- `src/gemini_client.py` client with retry/backoff: `generate`, `generate_json`, `embed`
- `scripts/verify_env.py`, `scripts/health_check.py`
- `tests/`
