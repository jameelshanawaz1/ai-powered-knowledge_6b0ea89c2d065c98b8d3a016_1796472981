"""Post-deployment smoke test against a running API.
Usage: python scripts/smoke_test.py [--url http://localhost:8000]"""
import argparse
import json
import sys
import urllib.error
import urllib.request


def call(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, json.loads(raw) if raw else None


def run(base):
    results = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok), detail))

    s, h = call(base, "GET", "/health")
    check("health", s == 200 and h and h.get("status") == "ok", h)
    s, c = call(base, "POST", "/concepts", {"name": "Smoke test topic", "notes": "The mean is the sum divided by count. The median is the middle value."})
    check("create concept", s == 201 and c and "id" in c, s)
    if not (s == 201 and c):
        return results
    cid = c["id"]
    try:
        s, _ = call(base, "POST", f"/concepts/{cid}/reviews", {"score": 80})
        check("log review", s == 201, s)
        s, _ = call(base, "POST", f"/concepts/{cid}/reviews", {"score": 900})
        check("rejects invalid score", s == 422, s)
        s, r = call(base, "GET", f"/retention/{cid}")
        check("retention", s == 200 and r.get("status") == "tracked", s)
        s, q = call(base, "POST", f"/quiz/{cid}")
        check("quiz has 10 questions", s == 200 and q and len(q.get("questions", [])) == 10, s)
        if s == 200 and q:
            s, res = call(base, "POST", f"/quiz/{q['quiz_id']}/submit", {"answers": [0] * 10})
            check("quiz submit", s == 200 and res.get("total") == 10, s)
        s, p = call(base, "GET", "/progress")
        check("progress", s == 200 and "concepts" in p, s)
    finally:
        s, _ = call(base, "DELETE", f"/concepts/{cid}")
        check("cleanup", s == 204, s)
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--url", default="http://localhost:8000")
    a = ap.parse_args()
    try:
        res = run(a.url.rstrip("/"))
    except Exception as e:
        print("FAIL: cannot reach", a.url, e); sys.exit(2)
    for n, ok, d in res:
        print(f"[{'PASS' if ok else 'FAIL'}] {n} {'' if ok else d}")
    sys.exit(0 if all(ok for _, ok, _ in res) else 1)
