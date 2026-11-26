"""Flipkart has no public review API, so this collector imports review exports you place in
data/imports/flipkart/ (CSV or JSON: e.g. Kaggle datasets, your own legitimately obtained exports).
Column names are matched flexibly; see data/imports/flipkart/_example_format.csv."""
import csv
import json
from ..models import Review
from ..paths import IMPORT_DIR
from .base import BaseCollector
from .utils import clean_text, is_meaningful, relevance_ok

COLS = {
    "text":    ["review", "review_text", "reviewtext", "text", "content", "comment", "review text"],
    "rating":  ["rating", "ratings", "stars", "star_rating"],
    "product": ["product", "product_name", "productname", "title", "name", "product name"],
    "author":  ["author", "reviewer", "user", "username", "reviewer_name"],
    "date":    ["date", "review_date", "posted_at", "reviewed_on"],
    "votes":   ["helpful", "helpful_votes", "upvotes", "likes", "thumbs_up"],
    "url":     ["url", "link", "review_url"],
}


def _pick(row_lower: dict, field: str):
    for c in COLS[field]:
        if c in row_lower and str(row_lower[c]).strip() != "":
            return row_lower[c]
    return None


def _num(x, cast=float, default=None):
    try:
        return cast(float(str(x).strip().split()[0]))
    except (ValueError, TypeError, IndexError):
        return default


def _read_rows(path):
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else data.get("reviews", [])
    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(path, newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    return []


class FlipkartCollector(BaseCollector):
    name = "flipkart"

    def is_configured(self):
        files = self._files()
        if files:
            return True, ""
        return False, f"No import files in {IMPORT_DIR} (add a .csv/.json of Flipkart reviews)"

    def _files(self):
        if not IMPORT_DIR.exists():
            return []
        return [p for p in IMPORT_DIR.iterdir()
                if p.suffix.lower() in (".csv", ".json") and not p.name.startswith("_")]

    def collect(self, query, limit, progress=None):
        reviews = []
        for path in self._files():
            self._say(progress, f"Flipkart: reading {path.name}")
            rows = _read_rows(path)
            has_product_col = bool(rows) and any(c in COLS["product"] for c in (k.lower() for k in rows[0]))
            if not has_product_col and not relevance_ok(path.stem.replace("_", " "), query):
                continue                                   # file name must match when rows carry no product
            for row in rows:
                low = {str(k).strip().lower(): v for k, v in row.items()}
                if has_product_col and not relevance_ok(str(_pick(low, "product") or ""), query):
                    continue
                text = clean_text(str(_pick(low, "text") or ""))
                if not is_meaningful(text):
                    continue
                reviews.append(Review(
                    source="flipkart", text=text, rating=_num(_pick(low, "rating")),
                    author=str(_pick(low, "author") or ""), url=str(_pick(low, "url") or ""),
                    posted_at=str(_pick(low, "date") or ""), helpful_votes=_num(_pick(low, "votes"), int, 0),
                    meta={"file": path.name, "product": str(_pick(low, "product") or "")}))
        reviews.sort(key=lambda r: r.helpful_votes, reverse=True)
        return reviews[:limit]
