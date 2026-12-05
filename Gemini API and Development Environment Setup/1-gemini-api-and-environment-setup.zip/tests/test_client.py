from types import SimpleNamespace as NS
import pytest
from src.config import Settings, mask_key, load_settings
from src.gemini_client import GeminiClient


class FakeModels:
    def __init__(self): self.calls = 0
    def generate_content(self, **kw):
        self.calls += 1
        return NS(text='{"ok": true}')
    def embed_content(self, **kw):
        return NS(embeddings=[NS(values=[0.1, 0.2])])


def make(fm=None):
    return GeminiClient(Settings("AIzaSECRETKEY123456"), client=NS(models=fm or FakeModels()))


def test_mask_and_repr_hide_key():
    s = Settings("AIzaSECRETKEY123456")
    assert "SECRETKEY" not in repr(s) and mask_key("") == "(not set)"


def test_missing_key_raises(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(RuntimeError):
        load_settings()


def test_json_and_embed(monkeypatch):
    c = make()
    monkeypatch.setattr("src.gemini_client.GeminiClient._cfg", lambda self, **kw: None)
    assert c.generate_json("x") == {"ok": True}
    assert c.embed(["a"]) == [[0.1, 0.2]]


def test_retry_then_success(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr("src.gemini_client.GeminiClient._cfg", lambda self, **kw: None)
    class Flaky(FakeModels):
        def generate_content(self, **kw):
            self.calls += 1
            if self.calls < 3: raise RuntimeError("503")
            return NS(text="hello")
    fm = Flaky()
    assert make(fm).generate("x") == "hello" and fm.calls == 3
