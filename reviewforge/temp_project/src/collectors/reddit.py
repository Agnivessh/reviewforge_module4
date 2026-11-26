"""Reddit collector — powered by Tavily Search API (no Reddit OAuth needed).

Runs multiple targeted search queries scoped to reddit.com and aggregates
results to maximise the number of unique review snippets returned.
"""
import re
from ..config import get_key
from ..models import Review
from .base import BaseCollector, CollectorError, TIMEOUT
from .utils import RateLimiter, clean_text, is_meaningful, relevance_ok

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
TAVILY_MAX_PER_CALL = 20          # Tavily hard cap per request

_REDDIT_URL_RE = re.compile(
    r"reddit\.com/r/(?P<sub>[^/]+)/comments/(?P<id>[^/]+)", re.IGNORECASE
)

# Query templates — {q} is replaced with the product query
QUERY_TEMPLATES = [
    "{q} review reddit",
    "{q} user experience reddit",
    "{q} pros cons reddit",
    "{q} problems issues reddit",
    "{q} worth buying reddit",
    "{q} honest opinion reddit",
    "{q} long term review reddit",
    "{q} camera battery performance reddit",
]


def _extract_subreddit(url: str) -> str:
    m = _REDDIT_URL_RE.search(url or "")
    return f"r/{m.group('sub')}" if m else "reddit"


class RedditCollector(BaseCollector):
    name = "reddit"

    def __init__(self, session=None):
        super().__init__(session)
        self._limiter = RateLimiter(0.5)   # polite gap between Tavily calls

    def is_configured(self):
        if get_key("TAVILY_API_KEY"):
            return True, ""
        return False, "TAVILY_API_KEY not set"

    def _search(self, query: str) -> list[dict]:
        """Single Tavily call — returns up to TAVILY_MAX_PER_CALL results."""
        payload = {
            "api_key": get_key("TAVILY_API_KEY"),
            "query": query,
            "search_depth": "advanced",
            "include_domains": ["reddit.com"],
            "max_results": TAVILY_MAX_PER_CALL,
            "include_answer": False,
        }
        self._limiter.wait()
        r = self.session.post(TAVILY_SEARCH_URL, json=payload, timeout=TIMEOUT)
        if r.status_code == 401:
            raise CollectorError("Tavily authentication failed — check TAVILY_API_KEY.")
        if r.status_code == 429:
            raise CollectorError("Tavily rate limit hit — slow down or upgrade plan.")
        if r.status_code != 200:
            raise CollectorError(f"Tavily API error {r.status_code}: {r.text[:200]}")
        return r.json().get("results", [])

    def collect(self, query: str, limit: int, progress=None) -> list[Review]:
        self._say(progress, "Reddit (Tavily): starting multi-query search…")

        # ── 1. Fire all query variants, stop early once we have enough raw hits ──
        raw: list[dict] = []
        seen_urls: set[str] = set()

        for template in QUERY_TEMPLATES:
            # Already have plenty of raw material → stop calling API
            if len(raw) >= limit * 3:
                break
            q = template.format(q=query)
            self._say(progress, f"Reddit (Tavily): querying — {q}")
            try:
                results = self._search(q)
            except CollectorError as exc:
                self._say(progress, f"Reddit (Tavily): skipping query ({exc})")
                continue

            added = 0
            for item in results:
                url = item.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    raw.append(item)
                    added += 1
            self._say(progress, f"Reddit (Tavily): +{added} new results (total raw: {len(raw)})")

        # ── 2. Convert to Review objects ──────────────────────────────────────
        reviews: list[Review] = []
        for item in raw:
            if len(reviews) >= limit:
                break

            url     = item.get("url", "")
            title   = item.get("title", "")
            content = clean_text(item.get("content", ""))

            if not relevance_ok(title + " " + content, query):
                continue
            if not is_meaningful(content):
                continue

            subreddit = _extract_subreddit(url)
            reviews.append(
                Review(
                    source="reddit",
                    text=content,
                    author="",
                    url=url,
                    posted_at=item.get("published_date", ""),
                    helpful_votes=0,
                    meta={
                        "subreddit": subreddit,
                        "post_title": title,
                        "post_score": 0,
                        "kind": "tavily_snippet",
                        "tavily_score": item.get("score", 0.0),
                    },
                )
            )

        self._say(progress, f"Reddit (Tavily): collected {len(reviews)} reviews from {len(raw)} raw results.")
        return reviews[:limit]
