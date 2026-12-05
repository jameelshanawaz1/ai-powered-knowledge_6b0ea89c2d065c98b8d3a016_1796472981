import json
import os
import re
import time


class GeminiJSONClient:
    """Thin Gemini wrapper returning parsed JSON, with retry/backoff."""

    def __init__(self, api_key=None, model=None, max_retries=3):
        from google import genai
        self.client = genai.Client(api_key=api_key or os.environ["GEMINI_API_KEY"])
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.max_retries = max_retries

    def generate_json(self, prompt, system=None):
        from google.genai import types
        cfg = types.GenerateContentConfig(system_instruction=system, temperature=0.4,
                                          response_mime_type="application/json")
        for attempt in range(1, self.max_retries + 1):
            try:
                r = self.client.models.generate_content(model=self.model, contents=prompt, config=cfg)
                return json.loads(r.text)
            except Exception:
                if attempt == self.max_retries:
                    raise
                time.sleep(2 ** attempt)


class MockLLM:
    """Offline deterministic stand-in. Dispatches on the 'TASK:' marker in the prompt."""

    def generate_json(self, prompt, system=None):
        if "TASK: RETENTION" in prompt:
            return self._retention(prompt)
        if "TASK: QUIZ" in prompt:
            return self._quiz(prompt)
        raise ValueError("unknown task")

    def _retention(self, prompt):
        metrics = json.loads(prompt.split("METRICS:", 1)[1].split("END_METRICS", 1)[0])
        out = []
        for m in metrics:
            risk = m["baseline_risk"]
            recs = {"high": ["Review this topic today with active recall", "Rework the questions you got wrong",
                             "Schedule a second short review within 48 hours"],
                    "medium": ["Do a short recall session before the due date", "Mix in practice questions"],
                    "low": ["Keep to the current schedule", "Try a harder application question"]}[risk]
            out.append({"topic": m["topic"], "risk_level": risk,
                        "forgetting_window_days": m["forgetting_window_days"],
                        "next_revision_date": m["next_revision_date"], "recommendations": recs})
        return {"topics": out}

    def _quiz(self, prompt):
        topic = re.search(r"Topic: (.*)", prompt).group(1).strip()
        n = int(re.search(r"exactly (\d+) multiple-choice", prompt).group(1))
        src = ""
        if "<<<" in prompt:
            src = prompt.split("<<<", 1)[1].rsplit(">>>", 1)[0]
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", src) if len(s.split()) > 3]
        qs = []
        for k in range(n):
            correct = sents[k % len(sents)] if sents else f"Core idea {k + 1} of {topic}"
            wrong = [f"Incorrect claim {k + 1}{c} about {topic}" for c in "abc"]
            opts = wrong[:]
            opts.insert(k % 4, correct)
            tag = "Reinforcement Q" if "previously missed" in prompt else "Q"
            qs.append({"question": f"Which statement about {topic} is correct? ({tag}{k + 1})", "options": opts,
                       "answer_index": k % 4, "explanation": f"Option {'ABCD'[k % 4]} matches the material.",
                       "difficulty": "medium"})
        return {"topic": topic, "questions": qs}


SYSTEM_QUIZ = ("You are an expert assessment designer. Write clear multiple-choice questions with exactly 4 options and one correct answer. "
               "If source material is given, use only it. Output ONLY valid JSON.")
