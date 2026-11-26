"""YouTube Data API v3: find review videos for a product, then pull their top comments."""
from ..config import get_key
from ..models import Review
from .base import BaseCollector, CollectorError, TIMEOUT
from .utils import clean_text, is_meaningful, relevance_ok

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
COMMENTS_URL = "https://www.googleapis.com/youtube/v3/commentThreads"


class YouTubeCollector(BaseCollector):
    name = "youtube"
    MAX_VIDEOS = 6
    MAX_PAGES_PER_VIDEO = 2

    def is_configured(self):
        return (True, "") if get_key("YOUTUBE_API_KEY") else (False, "YOUTUBE_API_KEY not set")

    # ── helpers ────────────────────────────────────────────────────────────
    def _get(self, url, params):
        r = self.session.get(url, params={**params, "key": get_key("YOUTUBE_API_KEY")}, timeout=TIMEOUT)
        if r.status_code == 200:
            return r.json()
        try:
            reason = r.json()["error"]["errors"][0]["reason"]
        except Exception:                                  # noqa: BLE001
            reason = ""
        if reason == "commentsDisabled":
            return None                                    # just skip this video
        if reason in ("quotaExceeded", "dailyLimitExceeded"):
            raise CollectorError("YouTube API daily quota exceeded — try again tomorrow.")
        if r.status_code in (400, 403) and reason in ("keyInvalid", "badRequest", "forbidden", "accessNotConfigured"):
            raise CollectorError(f"YouTube API rejected the key ({reason}). Check the key and that YouTube Data API v3 is enabled.")
        raise CollectorError(f"YouTube API error {r.status_code} ({reason or 'unknown'})")

    def _find_videos(self, query):
        data = self._get(SEARCH_URL, {"part": "snippet", "q": f"{query} review", "type": "video",
                                      "maxResults": 15, "order": "relevance", "relevanceLanguage": "en"})
        vids = [{"id": it["id"]["videoId"], "title": it["snippet"]["title"], "channel": it["snippet"]["channelTitle"]}
                for it in (data or {}).get("items", []) if it.get("id", {}).get("videoId")]
        relevant = [v for v in vids if relevance_ok(v["title"], query)]
        return (relevant or vids[:3])[: self.MAX_VIDEOS]

    def _comments(self, video, want):
        out, token = [], None
        for _ in range(self.MAX_PAGES_PER_VIDEO):
            params = {"part": "snippet", "videoId": video["id"], "maxResults": 100,
                      "order": "relevance", "textFormat": "plainText"}
            if token:
                params["pageToken"] = token
            data = self._get(COMMENTS_URL, params)
            if not data:
                break
            for it in data.get("items", []):
                top = it["snippet"]["topLevelComment"]
                sn = top["snippet"]
                text = clean_text(sn.get("textDisplay", ""))
                if not is_meaningful(text):
                    continue
                out.append(Review(
                    source="youtube", text=text, author=sn.get("authorDisplayName", ""),
                    url=f"https://www.youtube.com/watch?v={video['id']}&lc={top['id']}",
                    posted_at=sn.get("publishedAt", ""), helpful_votes=int(sn.get("likeCount", 0)),
                    meta={"video_id": video["id"], "video_title": video["title"], "channel": video["channel"]}))
                if len(out) >= want:
                    return out
            token = data.get("nextPageToken")
            if not token:
                break
        return out

    # ── public ─────────────────────────────────────────────────────────────
    def collect(self, query, limit, progress=None):
        self._say(progress, "YouTube: searching review videos…")
        videos = self._find_videos(query)
        if not videos:
            return []
        reviews = []
        for v in videos:
            if len(reviews) >= limit:
                break
            self._say(progress, f"YouTube: reading comments on “{v['title'][:55]}”")
            reviews += self._comments(v, limit - len(reviews))
        return reviews[:limit]
