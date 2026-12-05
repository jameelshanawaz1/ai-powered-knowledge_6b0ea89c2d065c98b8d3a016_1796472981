from datetime import date, timedelta
import pytest
from app.llm import MockLLM
import app.service as svc


def d(n): return (date.today() - timedelta(days=n)).isoformat()


def test_concept_crud_and_validation():
    c = svc.add_concept("  Linear   algebra ", "notes")
    assert c["name"] == "Linear algebra"
    with pytest.raises(svc.Invalid): svc.add_concept("linear algebra")
    with pytest.raises(svc.Invalid): svc.add_concept("  ")
    assert svc.update_concept(c["id"], notes="new")["notes"] == "new"
    svc.delete_concept(c["id"])
    with pytest.raises(svc.NotFound): svc.get_concept(c["id"])
    with pytest.raises(svc.NotFound): svc.delete_concept("nope")


def test_review_validation_and_retention():
    c = svc.add_concept("Stats")
    assert svc.retention_for(c["id"])["status"] == "not_started"
    for bad in (-1, 101, "x", True):
        with pytest.raises(svc.Invalid): svc.add_review(c["id"], bad)
    with pytest.raises(svc.Invalid): svc.add_review(c["id"], 50, (date.today() + timedelta(days=2)).isoformat())
    with pytest.raises(svc.Invalid): svc.add_review(c["id"], 50, "not-a-date")
    with pytest.raises(svc.NotFound): svc.add_review("zzz", 50)
    svc.add_review(c["id"], 90, d(10)); svc.add_review(c["id"], 90, d(0))
    r = svc.retention_for(c["id"])
    assert r["risk"] == "low" and r["retention"] > 0.9 and r["reviews"] == 2


def test_overview_orders_high_risk_first_and_curve_decays():
    a, b = svc.add_concept("Old"), svc.add_concept("Fresh")
    svc.add_review(a["id"], 60, d(30)); svc.add_review(b["id"], 95, d(0))
    ov = svc.retention_overview()
    assert ov[0]["name"] == "Old" and ov[0]["risk"] == "high"
    pts = svc.retention_curve(b["id"], 10)["points"]
    assert len(pts) == 11 and pts[0]["retention"] > pts[-1]["retention"]
    assert svc.retention_curve(svc.add_concept("None")["id"])["points"] == []


def test_quiz_flow_hides_answers_scores_and_logs_review():
    c = svc.add_concept("Statistics", "The mean is the sum divided by count. The median is the middle value. The mode is most frequent.")
    q = svc.generate_quiz(MockLLM(), c["id"])
    assert len(q["questions"]) == 10 and "answer_index" not in q["questions"][0]
    stored = svc._load()["quizzes"][q["quiz_id"]]
    res = svc.submit_quiz(q["quiz_id"], [x["answer_index"] for x in stored["questions"]])
    assert res["score_percent"] == 100 and svc.retention_for(c["id"])["reviews"] == 1
    res = svc.submit_quiz(q["quiz_id"], [None] * 10)
    assert res["correct"] == 0
    with pytest.raises(svc.Invalid): svc.submit_quiz(q["quiz_id"], [0] * 3)
    with pytest.raises(svc.Invalid): svc.submit_quiz(q["quiz_id"], [9] * 10)
    with pytest.raises(svc.NotFound): svc.submit_quiz("nope", [0] * 10)


def test_quiz_generation_failure_is_reported():
    c = svc.add_concept("X")
    class Bad:
        def generate_json(self, p, system=None): return {"questions": []}
    with pytest.raises(svc.Invalid): svc.generate_quiz(Bad(), c["id"])


def test_progress_summary():
    c = svc.add_concept("A"); svc.add_review(c["id"], 50, d(40))
    p = svc.progress()
    assert p["concepts"] == 1 and "A" in p["at_risk"] and p["quizzes_taken"] == 0


def test_delete_cascades():
    c = svc.add_concept("A"); svc.add_review(c["id"], 80)
    q = svc.generate_quiz(MockLLM(), c["id"]); svc.delete_concept(c["id"])
    db = svc._load()
    assert not db["reviews"] and not db["quizzes"]
