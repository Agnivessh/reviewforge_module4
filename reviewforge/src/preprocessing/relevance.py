import re
import numpy as np
from .lexicon import aspects_in, toks

# Heuristic blend (tunable; calibrate in the evaluation module):
W_SIM, W_MENTION, W_ASPECT = 0.40, 0.25, 0.35
SIM_FULL = 0.45          # cosine similarity that counts as "fully similar" to the product anchor

# Words that strongly signal a comment is about the VIDEO, not the product
_VIDEO_ONLY = re.compile(
    r"\b(video|upload|part\s*\d|next video|make a video|please review|banao|banayo|"
    r"great video|nice video|good video|amazing video|loved the video|helpful video|"
    r"watching from|watched your|seen your|your content|your channel|is video|this video)\b",
    re.I
)


def relevance_scores(texts: list[str], text_emb: np.ndarray, anchor_emb: np.ndarray, query: str) -> list[float]:
    """Relevance of each review to the product = embedding similarity to product anchors
    + whether the product name is mentioned + whether a product-aspect word appears.
    Reviews that only talk about the video are heavily penalised."""
    if len(texts) == 0:
        return []
    sim = (text_emb @ anchor_emb.T).max(axis=1)
    q = set(toks(query))
    out = []
    for t, s in zip(texts, sim):
        mention = len(q & set(toks(t))) / len(q) if q else 0.0
        aspect = 1.0 if aspects_in(t) else 0.0
        score = W_SIM * min(1.0, max(float(s), 0.0) / SIM_FULL) + W_MENTION * mention + W_ASPECT * aspect
        # Hard-penalise comments that are purely about the video
        if _VIDEO_ONLY.search(t) and aspect == 0.0 and mention < 0.3:
            score *= 0.3
        out.append(round(float(min(score, 1.0)), 4))
    return out
