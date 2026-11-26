"""Headless test of Module 3:  python scripts/run_collect.py "Samsung Galaxy S25" [--limit 50] [--no-cache]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.paths import DB_PATH, ensure_dirs
from src.logger import setup_logging
from src.config import load_env, load_settings
from src.db import Database
from src.collectors.manager import collect_reviews

ap = argparse.ArgumentParser()
ap.add_argument("product")
ap.add_argument("--limit", type=int, default=None)
ap.add_argument("--no-cache", action="store_true")
a = ap.parse_args()

ensure_dirs(); setup_logging(); load_env()
db = Database(DB_PATH)
s = load_settings(db)
if a.limit:
    s.max_reviews_per_source = a.limit
if a.no_cache:
    s.cache_ttl_hours = 0

res = collect_reviews(a.product, s, db, progress=print)
print("\n=== per source ===")
for k, v in res.sources.items():
    print(f"{k:9} {v.status:8} n={v.count:<4} cache={v.from_cache!s:5} {v.seconds:5.1f}s {v.error}")
print(f"\nTotal: {len(res.reviews)} reviews\n")
for r in res.reviews[:5]:
    print(f"[{r.source}] ({r.helpful_votes} votes) {r.text[:140]}")
