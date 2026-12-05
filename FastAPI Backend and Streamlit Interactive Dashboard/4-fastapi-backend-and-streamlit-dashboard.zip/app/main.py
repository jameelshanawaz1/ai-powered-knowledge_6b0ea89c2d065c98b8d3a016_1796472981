import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from . import service as svc

app = FastAPI(title="Knowledge Retention API", version="1.0")


def get_llm():
    if os.getenv("GEMINI_API_KEY") and os.getenv("USE_MOCK_LLM", "0") != "1":
        from .llm import GeminiJSONClient
        return GeminiJSONClient()
    from .llm import MockLLM
    return MockLLM()


def guard(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except svc.NotFound as e:
        raise HTTPException(404, str(e))
    except svc.Invalid as e:
        raise HTTPException(422, str(e))


class ConceptIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    notes: str = ""


class ConceptPatch(BaseModel):
    name: Optional[str] = None
    notes: Optional[str] = None


class ReviewIn(BaseModel):
    score: float = Field(ge=0, le=100)
    date: Optional[str] = None


class SubmitIn(BaseModel):
    answers: List[Optional[int]]


@app.get("/health")
def health():
    return {"status": "ok", "llm": "gemini" if os.getenv("GEMINI_API_KEY") and os.getenv("USE_MOCK_LLM", "0") != "1" else "mock"}


@app.post("/concepts", status_code=201)
def create_concept(c: ConceptIn): return guard(svc.add_concept, c.name, c.notes)


@app.get("/concepts")
def concepts(): return svc.list_concepts()


@app.get("/concepts/{cid}")
def concept(cid: str): return guard(svc.get_concept, cid)


@app.patch("/concepts/{cid}")
def patch_concept(cid: str, p: ConceptPatch): return guard(svc.update_concept, cid, p.name, p.notes)


@app.delete("/concepts/{cid}", status_code=204)
def remove_concept(cid: str): guard(svc.delete_concept, cid)


@app.post("/concepts/{cid}/reviews", status_code=201)
def review(cid: str, r: ReviewIn): return guard(svc.add_review, cid, r.score, r.date)


@app.get("/retention")
def retention(): return svc.retention_overview()


@app.get("/retention/{cid}")
def retention_one(cid: str): return guard(svc.retention_for, cid)


@app.get("/retention/{cid}/curve")
def curve(cid: str, days: int = 30): return guard(svc.retention_curve, cid, min(max(days, 1), 365))


@app.post("/quiz/{cid}")
def quiz(cid: str): return guard(svc.generate_quiz, get_llm(), cid)


@app.post("/quiz/{qid}/submit")
def submit(qid: str, s: SubmitIn): return guard(svc.submit_quiz, qid, s.answers)


@app.get("/progress")
def prog(): return svc.progress()
