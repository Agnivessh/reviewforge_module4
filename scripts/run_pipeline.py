"""Headless Modules 3+4:  python scripts/run_pipeline.py "Samsung Galaxy S25" [--limit 100] [--no-cache]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.paths import DB_PATH, ensure_dirs
from src.logger import setup_logging
from src.config import load_env, load_settings
from src.db import Database
from src.collectors.manager import collect_reviews
from src.preprocessing.pipeline import process_reviews

ap = argparse.ArgumentParser()
ap.add_argument("product")
ap.add_argument("--limit", type=int)
ap.add_argument("--no-cache", action="store_true")
a = ap.parse_args()

ensure_dirs(); setup_logging(); load_env()
db = Database(DB_PATH)
s = load_settings(db)
if a.limit: s.max_reviews_per_source = a.limit
if a.no_cache: s.cache_ttl_hours = 0

col = collect_reviews(a.product, s, db, progress=print)
for k, v in col.sources.items():
    print(f"  {k:9} {v.status:8} n={v.count:<4} {v.error}")
res = process_reviews(col.reviews, a.product, s, progress=print)
print("\n=== funnel ===")
print(f"collected {res.stats['input']}  ->  kept {res.stats['kept']}")
for k, v in res.stats["dropped"].items():
    print(f"  dropped {k:12} {v}")
print("embedder:", res.stats["embedder"], res.stats["embedder_note"])
print("\n=== sample dropped ===")
for r in [r for r in res.reviews if not r.kept][:8]:
    print(f"[{r.drop_reason}] spam={r.spam_prob} rel={r.relevance} flags={r.spam_flags} :: {r.text[:100]}")
print("\n=== sample kept ===")
for r in res.kept[:5]:
    print(f"[{r.source}] rel={r.relevance} spam={r.spam_prob} :: {r.clean_text[:120]}")
