import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def mask_key(key):
    if not key:
        return "(not set)"
    return key[:4] + "..." + key[-4:] if len(key) > 10 else "****"


@dataclass(frozen=True)
class Settings:
    api_key: str
    model: str = "gemini-2.5-flash"
    embed_model: str = "gemini-embedding-001"
    max_retries: int = 3

    def __repr__(self):
        return f"Settings(api_key={mask_key(self.api_key)!r}, model={self.model!r})"


def load_settings():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key == "your_key_here":
        raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")
    return Settings(key, os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                    os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001"),
                    int(os.getenv("MAX_RETRIES", "3")))
