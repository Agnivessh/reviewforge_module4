import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import AppSettings
from src.db import Database
from src.models import Review
from src.preprocessing.cleaning import clean_for_nlp
from src.preprocessing.language import detect_language
from src.preprocessing.spam import score_spam
from src.preprocessing.embeddings import HashingEmbedder
from src.preprocessing.pipeline import process_reviews

Q = "Samsung Galaxy S25"
GOOD = "Battery life on the Samsung Galaxy S25 is excellent, easily lasts a full day with heavy use"


class Unit(unittest.TestCase):
    def test_clean(self):
        t = clean_for_nlp("Sooooo good!!!!! see https://x.co/a at 2:35 @bob  <b>wow</b> the camera")
        self.assertNotIn("http", t); self.assertNotIn("2:35", t); self.assertNotIn("@bob", t); self.assertNotIn("<b>", t)
        self.assertNotIn("oooo", t)

    def test_language(self):
        self.assertEqual(detect_language("The camera is great but the battery drains quickly for me"), "en")
        self.assertEqual(detect_language("Snapdragon thermal throttling benchmark scores"), "en")
        self.assertEqual(detect_language("यह फोन बहुत अच्छा है और कैमरा भी शानदार है"), "other-script")

    def test_spam(self):
        p, f = score_spam("Subscribe to my channel http://spam.io use my code SAVE10", "Subscribe to my channel use my code SAVE10")
        self.assertGreaterEqual(p, 0.9); self.assertIn("link", f); self.assertIn("promo_phrase", f)
        p2, _ = score_spam(GOOD, GOOD)
        self.assertEqual(p2, 0.0)


class Pipeline(unittest.TestCase):
    def run_pipe(self, reviews):
        return process_reviews(reviews, Q, AppSettings(), category="Smartphones", embedder=HashingEmbedder())

    def test_funnel(self):
        revs = [
            Review("youtube", GOOD, author="a", helpful_votes=1),
            Review("reddit", GOOD, author="b", helpful_votes=9),                                   # duplicate, more votes -> wins
            Review("youtube", "Subscribe to my channel and use my code SAVE10 http://spam.example for phone discounts", author="c"),
            Review("youtube", "My cat knocked over the plant again this morning, such a mess to clean up", author="d"),
            Review("flipkart", "यह फोन बहुत अच्छा है और कैमरा भी शानदार है बहुत ही", author="e"),
            Review("youtube", "nice phone", author="f"),
        ]
        res = self.run_pipe(revs)
        d = res.stats["dropped"]
        self.assertEqual((d["too_short"], d["non_english"], d["spam"], d["duplicate"], d["irrelevant"]), (1, 1, 1, 1, 1))
        self.assertEqual(len(res.kept), 1)
        self.assertEqual(res.kept[0].helpful_votes, 9)
        self.assertEqual(revs[0].duplicate_of, 1)

    def test_copy_paste_farm(self):
        txt = "Amazing camera and battery on the Samsung Galaxy S25, totally worth the price you must buy it"
        res = self.run_pipe([Review("youtube", txt, author=a) for a in "xyz"])
        self.assertEqual(res.stats["dropped"]["spam"], 3)
        self.assertIn("copy_paste_cluster", res.reviews[0].spam_flags)

    def test_empty(self):
        self.assertEqual(self.run_pipe([]).stats["kept"], 0)

    def test_db_roundtrip(self):
        revs = [Review("youtube", GOOD, author="a", helpful_votes=1), Review("reddit", GOOD, author="b", helpful_votes=9)]
        res = self.run_pipe(revs)
        with tempfile.TemporaryDirectory() as d:
            db = Database(Path(d) / "t.db")
            aid = db.create_analysis(Q)
            db.save_reviews(aid, res.reviews)
            rows = db.get_reviews(aid)
            self.assertEqual([r["kept"] for r in rows], [False, True])
            self.assertEqual(rows[0]["duplicate_of"], rows[1]["id"])
            self.assertEqual(rows[0]["drop_reason"], "duplicate")
            self.assertEqual(len(db.get_reviews(aid, kept_only=True)), 1)

    def test_old_db_migrates(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "old.db"
            con = sqlite3.connect(path)
            con.executescript("CREATE TABLE analyses(id INTEGER PRIMARY KEY AUTOINCREMENT, product_name TEXT NOT NULL, category TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'running',"
                              " overall_score REAL, summary TEXT, n_reviews INTEGER DEFAULT 0, duration_s REAL, error TEXT, created_at TEXT NOT NULL);"
                              "CREATE TABLE reviews(id INTEGER PRIMARY KEY AUTOINCREMENT, analysis_id INTEGER, source TEXT, text TEXT,"
                              " rating REAL, author TEXT, url TEXT, posted_at TEXT, helpful_votes INTEGER, meta TEXT);")
            con.close()
            db = Database(path)                       # must add the new columns without error
            aid = db.create_analysis("x")
            self.assertEqual(db.save_reviews(aid, [Review("youtube", GOOD)]), 1)


if __name__ == "__main__":
    unittest.main()
