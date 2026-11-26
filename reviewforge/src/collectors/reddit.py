"""Reddit reviews via Tavily search API (no Reddit OAuth credentials needed)."""
from datetime import datetime, timezone
from ..config import get_key
from ..models import Review
from .base import BaseCollector, CollectorError, TIMEOUT
from .utils import RateLimiter, clean_text, is_meaningful, relevance_ok

TAVILY_SEARCH_URL = "https://api.tavily.com/search"


class RedditCollector(BaseCollector):
    name = "reddit"

    def __init__(self, session=None):
        super().__init__(session)
        self._limiter = RateLimiter(0.5)

    def is_configured(self):
        if get_key("TAVILY_API_KEY"):
            return True, ""
        return False, "TAVILY_API_KEY not set"

    def collect(self, query, limit, progress=None):
        self._say(progress, "Reddit: searching via Tavily…")
        api_key = get_key("TAVILY_API_KEY")

        payload = {
            "api_key": api_key,
            "query": f"site:reddit.com {query} review",
            "search_depth": "advanced",
            "max_results": min(limit, 20),
            "include_raw_content": False,
        }

        self._limiter.wait()
        r = self.session.post(TAVILY_SEARCH_URL, json=payload, timeout=TIMEOUT)
        if r.status_code != 200:
            raise CollectorError(
                f"Tavily API error {r.status_code}: {r.text[:200]}"
            )

        data = r.json()
        results = data.get("results", [])

        reviews = []
        for item in results:
            url = item.get("url", "")
            title = item.get("title", "")
            content = clean_text(item.get("content", ""))

            # Only keep actual Reddit URLs
            if "reddit.com" not in url:
                continue

            if not relevance_ok(title + " " + content, query):
                continue

            if not is_meaningful(content):
                continue

            # Extract subreddit from URL when possible (e.g. /r/gadgets/...)
            parts = url.split("/")
            subreddit = ""
            if "r" in parts:
                idx = parts.index("r")
                if idx + 1 < len(parts):
                    subreddit = parts[idx + 1]

            reviews.append(
                Review(
                    source="reddit",
                    text=content,
                    url=url,
                    meta={
                        "post_title": title,
                        "subreddit": subreddit,
                        "tavily_score": item.get("score", 0.0),
                    },
                )
            )
            if len(reviews) >= limit:
                break

        self._say(progress, f"Reddit: collected {len(reviews)} results via Tavily")
        return reviews[:limit]

