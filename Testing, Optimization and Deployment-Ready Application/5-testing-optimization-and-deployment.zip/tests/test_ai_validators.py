import copy
from datetime import date
import pytest
from src.llm import MockLLM
from src.ai_validators import validate_quiz_response, validate_retention_response

TODAY = date(2026, 12, 5)


def quiz(): return MockLLM().generate_json("TASK: QUIZ\nTopic: T\nexactly 10 multiple-choice questions")


def ret():
    m = [{"topic": "A", "baseline_risk": "high", "forgetting_window_days": 2, "next_revision_date": "2026-12-06"}]
    return MockLLM().generate_json("TASK: RETENTION\nMETRICS:" + __import__("json").dumps(m) + "END_METRICS")


def test_valid_responses_pass():
    assert validate_quiz_response(quiz()) == []
    assert validate_retention_response(ret(), ["A"], TODAY) == []


@pytest.mark.parametrize("mut,needle", [
    (lambda d: d["questions"].pop(), "exactly 10"),
    (lambda d: d["questions"][0].update(options=["a", "b"]), "4 non-empty"),
    (lambda d: d["questions"][0].update(options=["a", "A", "b", "c"]), "distinct"),
    (lambda d: d["questions"][0].update(answer_index="1"), "answer_index"),
    (lambda d: d["questions"][0].update(answer_index=True), "answer_index"),
    (lambda d: d["questions"][3].update(question=d["questions"][2]["question"]), "duplicate"),
    (lambda d: d["questions"][0].pop("explanation"), "explanation"),
])
def test_bad_quiz_detected(mut, needle):
    d = copy.deepcopy(quiz()); mut(d)
    assert any(needle in e for e in validate_quiz_response(d))


@pytest.mark.parametrize("bad", [None, [], "text", {"questions": "x"}, {}])
def test_garbage_quiz_roots(bad):
    assert validate_quiz_response(bad)


@pytest.mark.parametrize("patch,needle", [
    ({"risk_level": "extreme"}, "risk_level"),
    ({"forgetting_window_days": "3"}, "forgetting_window_days"),
    ({"forgetting_window_days": -2}, "forgetting_window_days"),
    ({"next_revision_date": "05/12/2026"}, "YYYY-MM-DD"),
    ({"next_revision_date": "2020-01-01"}, "past"),
    ({"recommendations": []}, "recommendations"),
    ({"recommendations": ["a", "b", "c", "d", "e"]}, "recommendations"),
    ({"topic": "Z"}, "unknown topic"),
])
def test_bad_retention_detected(patch, needle):
    d = copy.deepcopy(ret()); d["topics"][0].update(patch)
    assert any(needle in e for e in validate_retention_response(d, ["A"], TODAY))


def test_missing_topic_detected():
    assert any("missing topic" in e for e in validate_retention_response({"topics": []}, ["A"], TODAY))
