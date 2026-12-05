# Deployment Guide

## Local / server with Docker
1. `cp .env.example .env` and set `GEMINI_API_KEY`
2. `python scripts/predeploy_check.py`
3. `docker compose up --build -d`
4. `python scripts/smoke_test.py --url http://localhost:8000`
5. Open http://localhost:8501 (dashboard) and http://localhost:8000/docs (API)

## Configuration
| Variable | Purpose |
|---|---|
| GEMINI_API_KEY | Gemini key (secret; never commit) |
| GEMINI_MODEL | Model name; confirm it is current |
| USE_MOCK_LLM | `1` forces the offline mock |
| DATA_FILE | JSON store path (mounted volume `/data`) |
| API_URL | Dashboard to API address |

## Production notes
- Containers run as a non-root user; the data volume is persistent.
- The JSON file store suits a single instance. Use a database (e.g. PostgreSQL) for multiple replicas.
- Put a reverse proxy with HTTPS in front, and add authentication before exposing it publicly.
- Platform-hosted alternative: deploy the API as a web service (start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`) and the dashboard as a second service with `API_URL` set to the API's URL.
- Rotate the API key if it ever appears in logs or commits.
