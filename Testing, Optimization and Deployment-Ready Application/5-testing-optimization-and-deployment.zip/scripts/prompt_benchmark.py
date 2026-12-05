"""Compare prompt variants: validity rate, latency, prompt size.
Usage: python scripts/prompt_benchmark.py [--real] [--topics "A,B,C"] [--runs 3]
With the mock LLM all variants behave identically (it ignores prompt wording); use --real for meaningful numbers."""
import argparse
import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass
from src.ai_validators import validate_quiz_response
from prompts.variants import VARIANTS


def benchmark(client, topics, runs=3, variants=VARIANTS):
    report = {}
    for name, tpl in variants.items():
        lat, valid, total, fails = [], 0, 0, []
        for topic in topics:
            for _ in range(runs):
                prompt = tpl.format(topic=topic)
                t = time.perf_counter()
                try:
                    errs = validate_quiz_response(client.generate_json(prompt))
                except Exception as e:
                    errs = [f"call failure: {e}"]
                lat.append(time.perf_counter() - t)
                total += 1
                if errs:
                    fails.append({"topic": topic, "errors": errs[:2]})
                else:
                    valid += 1
        report[name] = {"runs": total, "valid_rate": round(valid / total, 3),
                        "avg_latency_s": round(statistics.fmean(lat), 3),
                        "p95_latency_s": round(sorted(lat)[max(0, int(len(lat) * 0.95) - 1)], 3),
                        "prompt_chars": len(tpl), "sample_failures": fails[:3]}
    best = max(report, key=lambda k: (report[k]["valid_rate"], -report[k]["avg_latency_s"]))
    return {"variants": report, "recommended": best}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--topics", default="Statistics,Linear algebra,Python basics")
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    from src.llm import MockLLM, GeminiJSONClient
    client = GeminiJSONClient() if a.real else MockLLM()
    out = benchmark(client, [t.strip() for t in a.topics.split(",")], a.runs)
    out["client"] = "gemini" if a.real else "mock (results not meaningful for prompt comparison)"
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "reports", "prompt_benchmark.json"), "w"), indent=2)
    for k, v in out["variants"].items():
        print(f"{k:<10} valid {v['valid_rate']:.0%}  avg {v['avg_latency_s']}s  p95 {v['p95_latency_s']}s  chars {v['prompt_chars']}")
    print("recommended:", out["recommended"], "| client:", out["client"])
