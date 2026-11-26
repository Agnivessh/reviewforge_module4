"""Configuration: secrets live in .env, preferences live in SQLite (settings table)."""
import os
from dataclasses import dataclass, field, asdict
from .paths import ENV_FILE

ENV_KEYS = ["YOUTUBE_API_KEY", "REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT", "LLM_API_KEY"]
SOURCES = ["youtube", "reddit", "flipkart", "amazon"]


# ── .env handling ───────────────────────────────────────────────────────────
def load_env(path=ENV_FILE):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ[k.strip()] = v.strip().strip('"').strip("'")


def save_env(values: dict, path=ENV_FILE):
    """Update/insert keys in .env, keeping comments and unrelated lines."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    remaining = dict(values)
    out = []
    for line in lines:
        key = line.split("=", 1)[0].strip()
        if "=" in line and not line.strip().startswith("#") and key in remaining:
            out.append(f"{key}={remaining.pop(key)}")
        else:
            out.append(line)
    out += [f"{k}={v}" for k, v in remaining.items()]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    for k, v in values.items():
        os.environ[k] = v


def get_key(name: str) -> str:
    return os.environ.get(name, "").strip()


# ── user preferences ────────────────────────────────────────────────────────
@dataclass
class AppSettings:
    sources: dict = field(default_factory=lambda: {"youtube": True, "reddit": True, "flipkart": True, "amazon": False})
    max_reviews_per_source: int = 200
    cache_ttl_hours: int = 24
    sentiment_model: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"
    absa_model: str = "yangheng/deberta-v3-base-absa-v1.1"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    llm_model: str = "claude-sonnet-5-5"
    # Module 4 – filtering
    spam_threshold: float = 0.6          # drop reviews with spam probability >= this
    duplicate_threshold: float = 0.90    # cosine similarity above which two reviews are duplicates
    relevance_threshold: float = 0.45    # drop reviews with relevance below this (raised from 0.30)
    keep_non_english: bool = False

    @classmethod
    def from_dict(cls, d: dict | None):
        base = cls()
        for k, v in (d or {}).items():
            if hasattr(base, k):
                setattr(base, k, v)
        return base

    def to_dict(self):
        return asdict(self)


def load_settings(db) -> AppSettings:
    return AppSettings.from_dict(db.get_setting("app_settings"))


def save_settings(db, s: AppSettings):
    db.set_setting("app_settings", s.to_dict())


def missing_keys(s: AppSettings) -> list[str]:
    """Which required credentials are not set for the currently enabled sources."""
    need = []
    if s.sources.get("youtube"):
        need.append("YOUTUBE_API_KEY")
    if s.sources.get("reddit"):
        need += ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"]
    need.append("LLM_API_KEY")
    return [k for k in need if not get_key(k)]
