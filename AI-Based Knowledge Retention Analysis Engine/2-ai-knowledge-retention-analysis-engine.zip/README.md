# Deliverable 2: AI-Based Knowledge Retention Analysis Engine

Hybrid engine: a transparent forgetting-curve model computes baseline metrics per topic, then Gemini turns them into retention risk, forgetting window, revision timing and personalized study recommendations. If the AI response is invalid, the engine falls back to the baseline so output is always usable.

## Pipeline
1. **Validate learner data** (`validation.py`): required fields, ISO dates, no future dates, score 0-100, duplicate removal, topic normalization; bad rows reported, not fatal.
2. **Baseline analysis** (`analysis.py`): R(t) = exp(-t/S); stability S grows with successful, well-spaced reviews and shrinks on failure. Outputs retention now, forgetting window (days until R < 0.6), next revision date (R = 0.85), baseline risk.
3. **AI processing** (`ai_engine.py`, `prompts.py`): metrics are sent to Gemini; response must be JSON and is validated (risk level, numeric window, ISO date, 2-4 recommendations, only known topics). One repair retry, then baseline fallback (`source: "baseline"`).
4. **Output**: per topic `risk_level, retention_now, forgetting_window_days, forgetting_window_date, next_revision_date, recommendations, source`.

## Learner data format
`[{"topic": "Statistics", "date": "2026-11-20", "score": 72, "minutes": 25}, ...]` (`minutes` optional)

## Run
```
pip install -r requirements.txt
python scripts/demo.py            # offline mock LLM
python scripts/demo.py --real     # Gemini (GEMINI_API_KEY in .env)
pytest
```
