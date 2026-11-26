"""SQLite storage: analysis history, collected reviews, API cache, settings."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS analyses (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name  TEXT NOT NULL,
    category      TEXT DEFAULT '',
    status        TEXT NOT NULL DEFAULT 'running',
    overall_score REAL,
    summary       TEXT,
    n_reviews     INTEGER DEFAULT 0,
    duration_s    REAL,
    error         TEXT,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_id   INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    source        TEXT NOT NULL,
    text          TEXT NOT NULL,
    rating        REAL,
    author        TEXT DEFAULT '',
    url           TEXT DEFAULT '',
    posted_at     TEXT DEFAULT '',
    helpful_votes INTEGER DEFAULT 0,
    meta          TEXT DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_reviews_analysis ON reviews(analysis_id);
CREATE TABLE IF NOT EXISTS api_cache (
    source     TEXT NOT NULL,
    query      TEXT NOT NULL,
    payload    TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (source, query)
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


REVIEW_EXTRA_COLS = {            # added in Module 4; migrated into existing databases automatically
    "clean_text":   "TEXT DEFAULT ''",
    "lang":         "TEXT DEFAULT ''",
    "spam_prob":    "REAL DEFAULT 0",
    "spam_flags":   "TEXT DEFAULT '[]'",
    "relevance":    "REAL DEFAULT 0",
    "duplicate_of": "INTEGER",
    "kept":         "INTEGER DEFAULT 1",
    "drop_reason":  "TEXT DEFAULT ''",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)
            cols = {r["name"] for r in c.execute("PRAGMA table_info(reviews)")}
            for name, ddl in REVIEW_EXTRA_COLS.items():
                if name not in cols:
                    c.execute(f"ALTER TABLE reviews ADD COLUMN {name} {ddl}")

    @contextmanager
    def _conn(self):
        # one short-lived connection per operation -> safe to call from worker threads
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    # ── analyses / history ─────────────────────────────────────────────────
    def create_analysis(self, product_name: str, category: str = "") -> int:
        with self._conn() as c:
            cur = c.execute("INSERT INTO analyses(product_name, category, status, created_at) VALUES (?,?,?,?)",
                            (product_name.strip(), category, "running", _now()))
            return cur.lastrowid

    def finish_analysis(self, analysis_id, status="done", overall_score=None, summary=None,
                        n_reviews=0, duration_s=None, error=None):
        with self._conn() as c:
            c.execute("""UPDATE analyses SET status=?, overall_score=?, summary=?, n_reviews=?, duration_s=?, error=?
                         WHERE id=?""",
                      (status, overall_score, json.dumps(summary) if summary is not None else None,
                       n_reviews, duration_s, error, analysis_id))

    def get_analysis(self, analysis_id) -> dict | None:
        with self._conn() as c:
            row = c.execute("SELECT * FROM analyses WHERE id=?", (analysis_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["summary"] = json.loads(d["summary"]) if d["summary"] else None
        return d

    def list_analyses(self, search: str = "", limit: int = 200) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM analyses WHERE product_name LIKE ? ORDER BY id DESC LIMIT ?",
                             (f"%{search.strip()}%", limit)).fetchall()
        return [dict(r) for r in rows]

    def delete_analysis(self, analysis_id):
        with self._conn() as c:
            c.execute("DELETE FROM analyses WHERE id=?", (analysis_id,))

    def clear_history(self) -> int:
        with self._conn() as c:
            return c.execute("DELETE FROM analyses").rowcount

    # ── reviews ────────────────────────────────────────────────────────────
    def save_reviews(self, analysis_id: int, reviews) -> int:
        ids = []
        with self._conn() as c:
            for r in reviews:
                cur = c.execute(
                    """INSERT INTO reviews(analysis_id, source, text, rating, author, url, posted_at, helpful_votes, meta,
                                           clean_text, lang, spam_prob, spam_flags, relevance, kept, drop_reason)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (analysis_id, r.source, r.text, r.rating, r.author, r.url, r.posted_at, r.helpful_votes,
                     json.dumps(r.meta), r.clean_text, r.lang, r.spam_prob, json.dumps(r.spam_flags),
                     r.relevance, 1 if r.kept else 0, r.drop_reason))
                ids.append(cur.lastrowid)
            for r, rid in zip(reviews, ids):          # duplicate_of: list index -> database id
                if r.duplicate_of is not None:
                    c.execute("UPDATE reviews SET duplicate_of=? WHERE id=?", (ids[r.duplicate_of], rid))
        return len(ids)

    def get_reviews(self, analysis_id: int, kept_only: bool = False) -> list[dict]:
        sql = "SELECT * FROM reviews WHERE analysis_id=?" + (" AND kept=1" if kept_only else "") + " ORDER BY id"
        with self._conn() as c:
            rows = c.execute(sql, (analysis_id,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["meta"] = json.loads(d["meta"] or "{}")
            d["spam_flags"] = json.loads(d.get("spam_flags") or "[]")
            d["kept"] = bool(d.get("kept", 1))
            out.append(d)
        return out

    # ── API response cache ─────────────────────────────────────────────────
    @staticmethod
    def _q(query: str) -> str:
        return " ".join(query.lower().split())

    def cache_get(self, source: str, query: str, ttl_hours: int = 24):
        with self._conn() as c:
            row = c.execute("SELECT payload, fetched_at FROM api_cache WHERE source=? AND query=?",
                            (source, self._q(query))).fetchone()
        if not row:
            return None
        age = datetime.now(timezone.utc) - datetime.fromisoformat(row["fetched_at"])
        if age > timedelta(hours=ttl_hours):
            return None
        return json.loads(row["payload"])

    def cache_set(self, source: str, query: str, payload):
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO api_cache(source, query, payload, fetched_at) VALUES (?,?,?,?)",
                      (source, self._q(query), json.dumps(payload), _now()))

    def clear_cache(self) -> int:
        with self._conn() as c:
            return c.execute("DELETE FROM api_cache").rowcount

    # ── settings ───────────────────────────────────────────────────────────
    def get_setting(self, key: str, default=None):
        with self._conn() as c:
            row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def set_setting(self, key: str, value):
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?,?)", (key, json.dumps(value)))
