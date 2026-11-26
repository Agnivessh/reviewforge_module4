"""Shared data schema. Every collector (Module 3) returns `Review`; Module 4 fills the processing fields."""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Review:
    source: str                       # youtube | reddit | flipkart
    text: str
    product_query: str = ""
    rating: Optional[float] = None    # 1-5 if the platform has one
    author: str = ""
    url: str = ""
    posted_at: str = ""               # ISO string
    helpful_votes: int = 0
    meta: dict = field(default_factory=dict)   # e.g. video title, subreddit, upvotes
    id: Optional[int] = None
    # ── filled by Module 4 (preprocessing) ──
    clean_text: str = ""
    lang: str = ""
    spam_prob: float = 0.0
    spam_flags: list = field(default_factory=list)
    relevance: float = 0.0
    duplicate_of: Optional[int] = None   # index of the kept representative (db id once stored)
    kept: bool = True
    drop_reason: str = ""                # too_short | non_english | spam | duplicate | irrelevant
