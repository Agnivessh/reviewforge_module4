import html
import re
import time

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


def tokens(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (s or "").lower())


def relevance_ok(text: str, query: str, threshold: float = 0.6) -> bool:
    """True if enough of the product-name tokens appear in `text` (cheap pre-filter; Module 4 does the real one)."""
    q = set(tokens(query))
    if not q:
        return True
    return len(q & set(tokens(text))) / len(q) >= threshold


def clean_text(s: str) -> str:
    s = html.unescape(s or "")
    s = _TAG.sub(" ", s)
    return _WS.sub(" ", s).strip()


def is_meaningful(s: str, min_chars: int = 40, min_words: int = 7) -> bool:
    """Require at least 40 chars and 7 words to filter out very short, low-info comments."""
    return len(s) >= min_chars and len(s.split()) >= min_words


class RateLimiter:
    """Sleep so that calls are at least `interval` seconds apart."""

    def __init__(self, interval: float):
        self.interval, self._last = interval, 0.0

    def wait(self):
        delta = time.time() - self._last
        if delta < self.interval:
            time.sleep(self.interval - delta)
        self._last = time.time()
