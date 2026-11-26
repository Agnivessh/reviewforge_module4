import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db import Database
from src.models import Review
from src.config import AppSettings, load_settings, save_settings, save_env, load_env, missing_keys


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "t.db")

    def tearDown(self):
        self.tmp.cleanup()

    def test_history_roundtrip(self):
        aid = self.db.create_analysis("Samsung Galaxy S25", "Smartphones")
        self.db.finish_analysis(aid, "done", 4.2, {"pros": ["battery"]}, 120, 3.5)
        a = self.db.get_analysis(aid)
        self.assertEqual(a["status"], "done")
        self.assertEqual(a["summary"]["pros"], ["battery"])
        self.assertEqual(len(self.db.list_analyses("galaxy")), 1)
        self.assertEqual(len(self.db.list_analyses("pixel")), 0)
        self.db.delete_analysis(aid)
        self.assertIsNone(self.db.get_analysis(aid))

    def test_reviews_cascade(self):
        aid = self.db.create_analysis("OnePlus 13")
        n = self.db.save_reviews(aid, [Review("reddit", "great phone", rating=5, meta={"sub": "oneplus"})])
        self.assertEqual(n, 1)
        self.assertEqual(self.db.get_reviews(aid)[0]["meta"]["sub"], "oneplus")
        self.db.delete_analysis(aid)
        self.assertEqual(self.db.get_reviews(aid), [])

    def test_cache_and_ttl(self):
        self.db.cache_set("youtube", "  iPhone 16  Pro", {"x": 1})
        self.assertEqual(self.db.cache_get("youtube", "iphone 16 pro"), {"x": 1})
        self.assertIsNone(self.db.cache_get("youtube", "iphone 16 pro", ttl_hours=0))
        self.assertEqual(self.db.clear_cache(), 1)

    def test_settings(self):
        s = load_settings(self.db)
        s.max_reviews_per_source = 100
        s.sources["amazon"] = True
        save_settings(self.db, s)
        s2 = load_settings(self.db)
        self.assertEqual(s2.max_reviews_per_source, 100)
        self.assertTrue(s2.sources["amazon"])

    def test_env_roundtrip(self):
        p = Path(self.tmp.name) / ".env"
        p.write_text("# comment\nYOUTUBE_API_KEY=old\nOTHER=1\n")
        save_env({"YOUTUBE_API_KEY": "new", "LLM_API_KEY": "k"}, p)
        txt = p.read_text()
        self.assertIn("# comment", txt); self.assertIn("OTHER=1", txt)
        self.assertIn("YOUTUBE_API_KEY=new", txt); self.assertIn("LLM_API_KEY=k", txt)
        for k in ("YOUTUBE_API_KEY", "LLM_API_KEY"):
            os.environ.pop(k, None)
        load_env(p)
        self.assertEqual(os.environ["YOUTUBE_API_KEY"], "new")
        self.assertEqual(missing_keys(AppSettings()), ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"])


if __name__ == "__main__":
    unittest.main()
