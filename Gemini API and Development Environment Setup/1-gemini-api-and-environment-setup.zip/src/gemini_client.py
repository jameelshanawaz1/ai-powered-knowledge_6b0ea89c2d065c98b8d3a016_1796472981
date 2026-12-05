import json
import time
from .config import Settings, load_settings


class GeminiClient:
    def __init__(self, settings=None, client=None):
        self.s = settings or load_settings()
        if client is None:
            from google import genai
            client = genai.Client(api_key=self.s.api_key)
        self.client = client

    def _retry(self, fn):
        for attempt in range(1, self.s.max_retries + 1):
            try:
                return fn()
            except Exception:
                if attempt == self.s.max_retries:
                    raise
                time.sleep(2 ** attempt)

    def _cfg(self, **kw):
        from google.genai import types
        return types.GenerateContentConfig(**kw)

    def generate(self, prompt, system=None, temperature=0.4):
        r = self._retry(lambda: self.client.models.generate_content(
            model=self.s.model, contents=prompt,
            config=self._cfg(system_instruction=system, temperature=temperature)))
        return r.text

    def generate_json(self, prompt, system=None):
        r = self._retry(lambda: self.client.models.generate_content(
            model=self.s.model, contents=prompt,
            config=self._cfg(system_instruction=system, response_mime_type="application/json")))
        return json.loads(r.text)

    def embed(self, texts):
        r = self._retry(lambda: self.client.models.embed_content(model=self.s.embed_model, contents=texts))
        return [e.values for e in r.embeddings]
