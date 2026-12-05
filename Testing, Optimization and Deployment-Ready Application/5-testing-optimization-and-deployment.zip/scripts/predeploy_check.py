"""Pre-deployment checks: required files, env template, secret scan, Docker/compose presence.
Usage: python scripts/predeploy_check.py [--root .]"""
import argparse
import os
import re
import sys

REQUIRED = ["Dockerfile.api", "Dockerfile.dashboard", "docker-compose.yml", ".env.example", ".dockerignore",
            "requirements.txt", ".gitignore", "DEPLOYMENT.md"]
ENV_VARS = ["GEMINI_API_KEY", "GEMINI_MODEL", "DATA_FILE", "API_URL", "USE_MOCK_LLM"]
SECRET = re.compile(r"AIza[0-9A-Za-z_\-]{30,}")
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", "reports"}


def check(root):
    problems = []
    for f in REQUIRED:
        if not os.path.exists(os.path.join(root, f)):
            problems.append(f"missing file: {f}")
    env = os.path.join(root, ".env.example")
    if os.path.exists(env):
        txt = open(env).read()
        for v in ENV_VARS:
            if v not in txt:
                problems.append(f".env.example lacks {v}")
    gi = os.path.join(root, ".gitignore")
    if os.path.exists(gi) and ".env" not in [l.strip() for l in open(gi)]:
        problems.append(".gitignore does not ignore .env")
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith((".png", ".jpg", ".zip", ".pyc")):
                continue
            try:
                if SECRET.search(open(os.path.join(dp, f), errors="ignore").read()):
                    problems.append(f"possible Gemini API key in {os.path.relpath(os.path.join(dp, f), root)}")
            except OSError:
                pass
    return problems


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default=".")
    p = check(ap.parse_args().root)
    print("\n".join(f"[FAIL] {x}" for x in p) or "[PASS] all pre-deployment checks")
    sys.exit(1 if p else 0)
