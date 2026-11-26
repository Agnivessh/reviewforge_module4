import os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db import Database
from src.config import AppSettings
from src.models import Review
from src.collectors.utils import relevance_ok, clean_text, is_meaningful
from src.collectors.youtube import YouTubeCollector
from src.collectors.reddit import RedditCollector
from src.collectors.flipkart import FlipkartCollector
from src.collectors.manager import collect_reviews
from src.collectors.base import BaseCollector, CollectorError


class Resp:
    def __init__(self, data, status=200): self._d, self.status_code = data, status
    def json(self): return self._d


class FakeSession:
    def __init__(self, routes): self.routes, self.calls = routes, []
    def _hit(self, url, **kw):
        self.calls.append(url)
        for key, data in self.routes.items():
            if key in url:
                return data if isinstance(data, Resp) else Resp(data)
        return Resp({}, 404)
    get = post = lambda self, url, **kw: self._hit(url, **kw)


class UtilTests(unittest.TestCase):
    def test_relevance(self):
        self.assertTrue(relevance_ok("Samsung Galaxy S25 Ultra review", "Samsung Galaxy S25"))
        self.assertFalse(relevance_ok("Best pizza in town", "Samsung Galaxy S25"))
    def test_clean(self):
        self.assertEqual(clean_text("Great &amp; <b>fast</b>\n phone"), "Great & fast phone")
        self.assertFalse(is_meaningful("nice"))


class YouTubeTests(unittest.TestCase):
    def test_collect(self):
        os.environ["YOUTUBE_API_KEY"] = "k"
        sess = FakeSession({
            "/search": {"items": [{"id": {"videoId": "v1"}, "snippet": {"title": "Samsung Galaxy S25 review", "channelTitle": "Tech"}},
                                  {"id": {"videoId": "v2"}, "snippet": {"title": "Cooking pasta", "channelTitle": "Chef"}}]},
            "commentThreads": {"items": [
                {"snippet": {"topLevelComment": {"id": "c1", "snippet": {"textDisplay": "Battery life is amazing, easily two days of use", "likeCount": 9, "authorDisplayName": "a", "publishedAt": "2025-01-01T00:00:00Z"}}}},
                {"snippet": {"topLevelComment": {"id": "c2", "snippet": {"textDisplay": "first", "likeCount": 1}}}}]}})
        revs = YouTubeCollector(sess).collect("Samsung Galaxy S25", 50)
        self.assertEqual(len(revs), 1)                        # short comment dropped, off-topic video skipped
        self.assertEqual(revs[0].helpful_votes, 9)
        self.assertIn("v1&lc=c1", revs[0].url)
    def test_quota(self):
        os.environ["YOUTUBE_API_KEY"] = "k"
        sess = FakeSession({"/search": Resp({"error": {"errors": [{"reason": "quotaExceeded"}]}}, 403)})
        with self.assertRaises(CollectorError):
            YouTubeCollector(sess).collect("x", 10)


class RedditTests(unittest.TestCase):
    def test_collect(self):
        os.environ.update(REDDIT_CLIENT_ID="i", REDDIT_CLIENT_SECRET="s")
        post = {"data": {"id": "p1", "title": "iPhone 16 Pro review after 3 months", "subreddit": "iphone", "num_comments": 20,
                         "score": 50, "selftext": "", "permalink": "/r/iphone/p1/", "author": "u"}}
        cm = lambda body, author="bob": {"kind": "t1", "data": {"body": body, "author": author, "score": 4, "permalink": "/r/iphone/p1/c/", "created_utc": 1700000000}}
        sess = FakeSession({
            "access_token": {"access_token": "tok"},
            "/search": {"data": {"children": [post]}},
            "/comments/p1": [{}, {"data": {"children": [cm("The camera is great but battery drains quickly for me"),
                                                         cm("Auto comment that should be skipped by author filter", "AutoModerator"),
                                                         cm("[removed]")]}}]})
        c = RedditCollector(sess); c._limiter.interval = 0
        revs = c.collect("iPhone 16 Pro", 50)
        self.assertEqual(len(revs), 1)
        self.assertEqual(revs[0].meta["subreddit"], "iphone")


class FlipkartTests(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "phones.csv").write_text(
                "Product Name,Rating,Review text,Helpful\n"
                "OnePlus 13 12GB,5,Super smooth performance and great display overall,7\n"
                "Random Fan,3,This is a review of a fan which is quite noisy at night,1\n", encoding="utf-8")
            (Path(d) / "_example.csv").write_text("product,review\nOnePlus 13,should be ignored by underscore rule here\n")
            with mock.patch("src.collectors.flipkart.IMPORT_DIR", Path(d)):
                revs = FlipkartCollector().collect("OnePlus 13", 50)
        self.assertEqual(len(revs), 1)
        self.assertEqual(revs[0].rating, 5.0)
        self.assertEqual(revs[0].helpful_votes, 7)


class ManagerTests(unittest.TestCase):
    def test_cache_and_failures(self):
        calls = {"n": 0}
        class Good(BaseCollector):
            name = "youtube"
            def collect(self, q, limit, progress=None):
                calls["n"] += 1; return [Review("youtube", "some long enough review text here")]
        class Bad(BaseCollector):
            name = "reddit"
            def collect(self, q, limit, progress=None): raise CollectorError("nope")
        class Unconfigured(BaseCollector):
            name = "flipkart"
            def is_configured(self): return False, "no files"
        with tempfile.TemporaryDirectory() as d:
            db = Database(Path(d) / "t.db")
            s = AppSettings(); s.sources["amazon"] = True
            reg = {"youtube": Good, "reddit": Bad, "flipkart": Unconfigured}
            r1 = collect_reviews("p", s, db, registry=reg)
            r2 = collect_reviews("p", s, db, registry=reg)
        self.assertEqual(len(r1.reviews), 1)
        self.assertEqual(r1.sources["reddit"].status, "failed")
        self.assertEqual(r1.sources["flipkart"].status, "skipped")
        self.assertEqual(r1.sources["amazon"].status, "skipped")
        self.assertTrue(r2.sources["youtube"].from_cache)
        self.assertEqual(calls["n"], 1)


if __name__ == "__main__":
    unittest.main()
