import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.gemini_client import GeminiClient


def run(name, fn):
    t = time.perf_counter()
    try:
        d = fn(); ok = True
    except Exception as e:
        d = f"{type(e).__name__}: {e}"; ok = False
    return {"check": name, "passed": ok, "seconds": round(time.perf_counter() - t, 3), "detail": str(d)[:120]}


def main():
    c = GeminiClient()
    checks = [
        run("text_generation", lambda: c.generate("Reply with the single word: OK").strip()),
        run("json_output", lambda: c.generate_json('Return JSON {"status":"ok"}')),
        run("embeddings", lambda: f"{len(c.embed(['spaced repetition'])[0])} dims"),
    ]
    bad = GeminiClient(c.s.__class__("invalid-key", c.s.model, c.s.embed_model, 1))
    def err():
        try:
            bad.generate("hi")
        except Exception as e:
            return f"failed as expected ({type(e).__name__})"
        raise AssertionError("invalid key did not fail")
    checks.append(run("invalid_key_handling", err))
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    json.dump({"all_passed": all(x["passed"] for x in checks), "checks": checks},
              open(os.path.join(ROOT, "reports", "connectivity_report.json"), "w"), indent=2)
    for x in checks:
        print(f"[{'PASS' if x['passed'] else 'FAIL'}] {x['check']:<22} {x['seconds']}s  {x['detail']}")
    sys.exit(0 if all(x["passed"] for x in checks) else 1)


main()
