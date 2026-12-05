import importlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


check("Python >= 3.10", sys.version_info >= (3, 10), sys.version.split()[0])
for mod in ("google.genai", "dotenv", "pytest"):
    try:
        importlib.import_module(mod); check(f"package {mod}", True)
    except ImportError:
        check(f"package {mod}", False, "-> pip install -r requirements.txt")
env = os.path.join(ROOT, ".env")
check(".env exists", os.path.exists(env), "" if os.path.exists(env) else "-> cp .env.example .env")
gi = os.path.join(ROOT, ".gitignore")
ignored = os.path.exists(gi) and any(l.strip() == ".env" for l in open(gi))
check(".env is git-ignored", ignored)
try:
    from src.config import load_settings
    s = load_settings(); check("GEMINI_API_KEY set", True, repr(s))
    check("key format plausible", s.api_key.startswith("AIza") or len(s.api_key) > 20)
except Exception as e:
    check("GEMINI_API_KEY set", False, str(e))
sys.exit(0 if all(results) else 1)
