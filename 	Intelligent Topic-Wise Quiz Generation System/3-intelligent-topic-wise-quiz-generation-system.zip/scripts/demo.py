import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass
from src.llm import MockLLM, GeminiJSONClient
from src.quiz_engine import generate_quizzes_for_topics, score_attempt, generate_reinforcement_quiz

real = "--real" in sys.argv
client = GeminiJSONClient() if real else MockLLM()
sources = {"Statistics": "The mean is the sum of values divided by their count. The median is the middle value when data is sorted. "
           "Standard deviation measures spread around the mean. A p-value is the probability of results at least as extreme as observed under the null hypothesis. "
           "Variance is the square of the standard deviation. The mode is the most frequent value. A larger sample reduces the variance of the sample mean. "
           "Correlation measures the strength of a linear relationship. A normal distribution is symmetric around its mean. The range is the maximum minus the minimum."}
res = generate_quizzes_for_topics(client, ["Statistics", "Linear algebra"], sources)
print("quizzes:", [(q["topic"], len(q["questions"])) for q in res["quizzes"]], "errors:", res["errors"])

quiz = res["quizzes"][0]
answers = [q["answer_index"] if i % 3 else (q["answer_index"] + 1) % 4 for i, q in enumerate(quiz["questions"])]
result = score_attempt(quiz, answers)
print("score:", result["correct"], "/", result["total"], result["level"])
rq = generate_reinforcement_quiz(client, quiz, result, sources.get(quiz["topic"]))
print("reinforcement quiz:", len(rq["questions"]), "questions, repeated:", rq["repeated_questions"])
os.makedirs(os.path.join(ROOT, "output"), exist_ok=True)
json.dump({"quizzes": res["quizzes"], "attempt": {k: v for k, v in result.items() if k != "missed"},
           "reinforcement": rq}, open(os.path.join(ROOT, "output", "quiz_demo.json"), "w"), indent=2)
