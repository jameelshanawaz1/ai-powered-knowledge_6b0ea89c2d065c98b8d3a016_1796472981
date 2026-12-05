import json
import os
from datetime import date
import pytest
from src.validation import validate_learner_data
from src.analysis import analyze_topics, stability
from src.ai_engine import RetentionEngine, validate_ai_response
from src.llm import MockLLM

TODAY = date(2026, 12, 5)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, "data", "sample_learner_data.json")))


def rec(topic, d, s): return {"topic": topic, "date": d, "score": s}


def test_validation_reports_and_skips_bad_rows():
    clean, issues = validate_learner_data(DATA, TODAY)
    assert len(clean) == 9
    text = " ".join(issues)
    assert "invalid date" in text and "missing topic" in text and "outside 0-100" in text and "future" in text


def test_validation_dedupes_and_rejects_non_list():
    r = rec("A", "2026-11-01", 70)
    clean, issues = validate_learner_data([r, dict(r)], TODAY)
    assert len(clean) == 1 and "duplicate" in issues[0]
    assert validate_learner_data("x")[0] == []


def test_analysis_decay_and_ordering():
    clean, _ = validate_learner_data(DATA, TODAY)
    m = {x["topic"]: x for x in analyze_topics(clean, TODAY)}
    assert m["Python basics"]["retention_now"] > m["Linear algebra"]["retention_now"]
    assert m["Linear algebra"]["baseline_risk"] == "high"
    assert m["Linear algebra"]["score_trend"] == -10.0


def test_stability_grows_on_success_shrinks_on_failure():
    c, _ = validate_learner_data([rec("a", "2026-11-01", 90), rec("a", "2026-11-04", 90)], TODAY)
    c2, _ = validate_learner_data([rec("a", "2026-11-01", 90), rec("a", "2026-11-04", 20)], TODAY)
    assert stability(c) > stability(c[:1]) > stability(c2)


def test_engine_with_mock_llm():
    out = RetentionEngine(MockLLM()).run(DATA, TODAY)
    assert out["ai_status"].startswith("ok") and out["summary"]["high"] >= 1
    assert all(t["source"] == "ai" and 2 <= len(t["recommendations"]) <= 4 for t in out["topics"])
    assert out["topics"][0]["risk_level"] == "high"


def test_fallback_when_ai_disabled_or_broken():
    out = RetentionEngine(None).run(DATA, TODAY)
    assert all(t["source"] == "baseline" for t in out["topics"])
    class Bad:
        def generate_json(self, p, system=None): return {"topics": [{"topic": "ghost"}]}
    out = RetentionEngine(Bad()).run(DATA, TODAY)
    assert all(t["source"] == "baseline" for t in out["topics"]) and "invalid" in out["ai_status"]
    class Boom:
        def generate_json(self, p, system=None): raise RuntimeError("api down")
    assert RetentionEngine(Boom()).run(DATA, TODAY)["topics"]


def test_repair_retry_succeeds():
    class Flaky:
        n = 0
        def generate_json(self, p, system=None):
            Flaky.n += 1
            return {"topics": []} if Flaky.n == 1 else MockLLM().generate_json(p)
    out = RetentionEngine(Flaky()).run(DATA, TODAY)
    assert "attempts: 2" in out["ai_status"]


def test_ai_validator_rules():
    good = {"topic": "A", "risk_level": "low", "forgetting_window_days": 3,
            "next_revision_date": "2026-12-10", "recommendations": ["a", "b"]}
    assert validate_ai_response({"topics": [good]}, ["A"], TODAY) == []
    for bad in ({"risk_level": "severe"}, {"forgetting_window_days": -1}, {"next_revision_date": "2026-01-01"},
                {"recommendations": ["one"]}, {"topic": "Z"}):
        assert validate_ai_response({"topics": [{**good, **bad}]}, ["A"], TODAY)


def test_no_valid_data():
    out = RetentionEngine(MockLLM()).run([{"topic": ""}], TODAY)
    assert out["topics"] == [] and out["data_issues"]
