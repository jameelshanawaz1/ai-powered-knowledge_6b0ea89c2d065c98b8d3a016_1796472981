import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass
from src.ai_engine import RetentionEngine
from src.llm import MockLLM, GeminiJSONClient

real = "--real" in sys.argv
client = GeminiJSONClient() if real else MockLLM()
data = json.load(open(os.path.join(ROOT, "data", "sample_learner_data.json")))
today = date.fromisoformat("2026-12-05")
result = RetentionEngine(client).run(data, today)
os.makedirs(os.path.join(ROOT, "output"), exist_ok=True)
json.dump(result, open(os.path.join(ROOT, "output", "retention_analysis.json"), "w"), indent=2)

print("LLM:", "Gemini" if real else "Mock", "|", result["ai_status"], "|", result["summary"])
for t in result["topics"]:
    print(f"- {t['topic']:<16} {t['risk_level']:<6} retention {t['retention_now']:.0%} "
          f"window {t['forgetting_window_days']}d revise {t['next_revision_date']} [{t['source']}]")
print("data issues:", result["data_issues"])
