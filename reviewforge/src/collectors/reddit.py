"""Reddit via the official OAuth API (application-only token). Needs a Reddit app: client id + secret."""
import time
from datetime import datetime, timezone
from ..config import get_key
from ..models import Review
from .base import BaseCollector, CollectorError, TIMEOUT
from .utils import RateLimiter, clean_text, is_meaningful, relevance_ok

TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
API = "https://oauth.reddit.com"
SKIP_AUTHORS = {"AutoModerator", "[deleted]"}


class RedditCollector(BaseCollector):
    name = "reddit"
    MAX_POSTS = 8

    def __init__(self, session=None):
        super().__init__(session)
        self._limiter = RateLimiter(0.7)      # stay well under Reddit's rate limit

    def is_configured(self):
        if get_key("REDDIT_CLIENT_ID") and get_key("REDDIT_CLIENT_SECRET"):
            return True, ""
        return False, "REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET not set"

    @property
    def _ua(self):
        return get_key("REDDIT_USER_AGENT") or "ReviewForge/1.0 (academic project)"

    def _auth_headers(self):
        r = self.session.post(TOKEN_URL, auth=(get_key("REDDIT_CLIENT_ID"), get_key("REDDIT_CLIENT_SECRET")),
                              data={"grant_type": "client_credentials"}, headers={"User-Agent": self._ua}, timeout=TIMEOUT)
        if r.status_code != 200 or "access_token" not in r.json():
            raise CollectorError(f"Reddit authentication failed ({r.status_code}). Check client id/secret.")
        return {"Authorization": f"bearer {r.json()['access_token']}", "User-Agent": self._ua}

    def _get(self, path, headers, params):
        self._limiter.wait()
        r = self.session.get(f"{API}{path}", headers=headers, params={**params, "raw_json": 1}, timeout=TIMEOUT)
        if r.status_code != 200:
            raise CollectorError(f"Reddit API error {r.status_code} on {path.split('/')[1]}")
        return r.json()

    @staticmethod
    def _iso(ts):
        return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="seconds") if ts else ""

    def collect(self, query, limit, progress=None):
        self._say(progress, "Reddit: authenticating…")
        headers = self._auth_headers()
        self._say(progress, "Reddit: searching discussions…")
        data = self._get("/search", headers, {"q": f"{query} review", "sort": "relevance", "type": "link", "limit": 25})
        posts = [c["data"] for c in data["data"]["children"]]
        posts = [p for p in posts if relevance_ok(p["title"], query) and p.get("num_comments", 0) >= 3][: self.MAX_POSTS]

        reviews = []
        for p in posts:
            if len(reviews) >= limit:
                break
            self._say(progress, f"Reddit: reading r/{p['subreddit']} — “{p['title'][:50]}”")
            base_meta = {"subreddit": p["subreddit"], "post_title": p["title"], "post_score": p.get("score", 0)}
            body = clean_text(p.get("selftext", ""))
            if len(body) >= 200:                           # long self-posts are often owner reviews
                reviews.append(Review("reddit", body, author=p.get("author", ""), helpful_votes=p.get("score", 0),
                                      url="https://www.reddit.com" + p["permalink"], posted_at=self._iso(p.get("created_utc")),
                                      meta={**base_meta, "kind": "post"}))
            thread = self._get(f"/comments/{p['id']}", headers, {"sort": "top", "limit": 100, "depth": 1})
            for c in thread[1]["data"]["children"]:
                if c.get("kind") != "t1":
                    continue
                d = c["data"]
                text = clean_text(d.get("body", ""))
                if d.get("author") in SKIP_AUTHORS or text in ("[removed]", "[deleted]") or not is_meaningful(text):
                    continue
                reviews.append(Review("reddit", text, author=d.get("author", ""), helpful_votes=d.get("score", 0),
                                      url="https://www.reddit.com" + d.get("permalink", ""),
                                      posted_at=self._iso(d.get("created_utc")), meta={**base_meta, "kind": "comment"}))
                if len(reviews) >= limit:
                    break
        return reviews[:limit]
