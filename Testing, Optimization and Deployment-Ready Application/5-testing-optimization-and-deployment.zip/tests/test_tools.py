import importlib.util, os, sys
from src.llm import MockLLM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_benchmark_runs_and_recommends():
    bench = load("prompt_benchmark")
    out = bench.benchmark(MockLLM(), ["A", "B"], runs=2)
    assert set(out["variants"]) == {"v1_basic", "v2_strict"}
    assert all(v["valid_rate"] == 1.0 and v["runs"] == 4 for v in out["variants"].values())
    assert out["recommended"] in out["variants"]


def test_benchmark_counts_failures():
    bench = load("prompt_benchmark")
    class Bad:
        def generate_json(self, p, system=None): return {"questions": []}
    out = bench.benchmark(Bad(), ["A"], runs=2)
    assert all(v["valid_rate"] == 0 and v["sample_failures"] for v in out["variants"].values())


def test_predeploy_passes_on_this_project():
    assert load("predeploy_check").check(ROOT) == []


def test_predeploy_flags_problems(tmp_path):
    pre = load("predeploy_check")
    (tmp_path / "leak.py").write_text('KEY = "AIza' + "x" * 35 + '"')
    (tmp_path / ".gitignore").write_text("__pycache__\n")
    p = " ".join(pre.check(str(tmp_path)))
    assert "missing file: Dockerfile.api" in p and "possible Gemini API key in leak.py" in p
    assert ".gitignore does not ignore .env" in p
