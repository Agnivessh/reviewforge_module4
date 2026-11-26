"""Module 4: clean -> language -> spam -> duplicates -> relevance. Nothing is deleted:
every review keeps its scores and a `drop_reason`, so the UI and later evaluation can show why."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import numpy as np

from ..collectors.utils import is_meaningful
from ..logger import get_logger
from .cleaning import clean_for_nlp
from .dedupe import cluster_duplicates
from .embeddings import get_embedder
from .language import detect_language
from .relevance import relevance_scores
from .spam import score_spam, COPY_PASTE_WEIGHT

log = get_logger("preprocessing")
REASONS = ["too_short", "non_english", "spam", "duplicate", "irrelevant"]


@dataclass
class ProcessingResult:
    reviews: list            # every input review, annotated
    stats: dict

    @property
    def kept(self):
        return [r for r in self.reviews if r.kept]


def _drop(r, reason):
    r.kept, r.drop_reason = False, reason


def process_reviews(reviews, query, settings, category="", progress=None, embedder=None) -> ProcessingResult:
    say = progress or (lambda m: None)
    n = len(reviews)

    # 1) clean + length + language ------------------------------------------------------------
    say(f"Cleaning {n} reviews…")
    for r in reviews:
        r.clean_text = clean_for_nlp(r.text)
        r.lang = detect_language(r.clean_text)
        r.kept, r.drop_reason, r.duplicate_of = True, "", None
        r.spam_prob, r.spam_flags, r.relevance = 0.0, [], 0.0
        if not is_meaningful(r.clean_text):
            _drop(r, "too_short")
        elif r.lang != "en" and not settings.keep_non_english:
            _drop(r, "non_english")
    cand = [i for i, r in enumerate(reviews) if r.kept]
    emb_name, emb_note = "", ""

    if cand:
        # 2) base spam score -----------------------------------------------------------------
        say("Scoring spam…")
        base = {}
        for i in cand:
            base[i], reviews[i].spam_flags = score_spam(reviews[i].text, reviews[i].clean_text)

        # 3) embeddings, duplicate clusters -----------------------------------------------------
        embedder = embedder or get_embedder(settings.embedding_model, say)
        emb_name, emb_note = embedder.name, getattr(embedder, "note", "")
        say(f"Embedding {len(cand)} reviews…")
        E = embedder.encode([reviews[i].clean_text for i in cand])
        say("Detecting duplicates…")
        labels = cluster_duplicates(E, settings.duplicate_threshold)
        groups = defaultdict(list)
        for local, lab in enumerate(labels):
            groups[lab].append(cand[local])

        # copy-paste farms: >=3 near-identical reviews from different authors
        for members in groups.values():
            authors = {reviews[i].author for i in members}
            if len(members) >= 3 and len(authors) >= 2:
                for i in members:
                    base[i] = min(1.0, base[i] + COPY_PASTE_WEIGHT)
                    reviews[i].spam_flags.append("copy_paste_cluster")

        for i in cand:
            reviews[i].spam_prob = round(base[i], 3)
            if reviews[i].spam_prob >= settings.spam_threshold:
                _drop(reviews[i], "spam")

        # keep one representative per duplicate cluster (most upvoted, then longest)
        for members in groups.values():
            alive = sorted((i for i in members if reviews[i].kept),
                           key=lambda i: (-reviews[i].helpful_votes, -len(reviews[i].clean_text), i))
            for dup in alive[1:]:
                reviews[dup].duplicate_of = alive[0]
                _drop(reviews[dup], "duplicate")

        # 4) relevance -------------------------------------------------------------------------
        say("Scoring relevance…")
        anchors = [
            f"{query} review",
            f"{query} {category} battery camera display performance price quality build design".replace("  ", " "),
            f"my experience with {query} pros cons",
            f"{query} worth buying problems issues",
        ]
        rel = relevance_scores([reviews[i].clean_text for i in cand], E, embedder.encode(anchors), query)
        for i, s in zip(cand, rel):
            reviews[i].relevance = s
            if reviews[i].kept and s < settings.relevance_threshold:
                _drop(reviews[i], "irrelevant")

    # stats ------------------------------------------------------------------------------------
    dropped = Counter(r.drop_reason for r in reviews if not r.kept)
    by_source = defaultdict(lambda: {"in": 0, "kept": 0})
    for r in reviews:
        by_source[r.source]["in"] += 1
        by_source[r.source]["kept"] += int(r.kept)
    stats = {
        "input": n,
        "kept": sum(r.kept for r in reviews),
        "dropped": {k: dropped.get(k, 0) for k in REASONS},
        "by_source": dict(by_source),
        "embedder": emb_name,
        "embedder_note": emb_note,
        "languages": dict(Counter(r.lang for r in reviews)),
        "thresholds": {"spam": settings.spam_threshold, "duplicate": settings.duplicate_threshold,
                       "relevance": settings.relevance_threshold},
    }
    log.info("processed %d reviews -> kept %d, dropped %s", n, stats["kept"], stats["dropped"])
    say(f"Kept {stats['kept']} of {n} reviews")
    return ProcessingResult(reviews, stats)
