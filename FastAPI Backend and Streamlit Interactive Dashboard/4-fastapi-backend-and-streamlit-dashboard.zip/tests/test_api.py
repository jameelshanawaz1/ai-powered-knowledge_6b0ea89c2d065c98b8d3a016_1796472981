import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_llm(monkeypatch):
    monkeypatch.setenv("USE_MOCK_LLM", "1")


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_full_flow():
    c = client.post("/concepts", json={"name": "Stats", "notes": "The mean is the sum divided by count."}).json()
    assert client.post("/concepts", json={"name": "stats"}).status_code == 422
    assert client.post(f"/concepts/{c['id']}/reviews", json={"score": 80}).status_code == 201
    assert client.post(f"/concepts/{c['id']}/reviews", json={"score": 500}).status_code == 422
    assert client.get("/retention").json()[0]["name"] == "Stats"
    q = client.post(f"/quiz/{c['id']}").json()
    assert len(q["questions"]) == 10
    r = client.post(f"/quiz/{q['quiz_id']}/submit", json={"answers": [0] * 10})
    assert r.status_code == 200 and r.json()["total"] == 10
    assert client.get("/progress").json()["quizzes_taken"] == 1
    assert client.get("/concepts/zzz").status_code == 404
    assert client.delete(f"/concepts/{c['id']}").status_code == 204
