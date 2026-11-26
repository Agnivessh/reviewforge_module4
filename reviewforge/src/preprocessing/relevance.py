import numpy as np
from .lexicon import aspects_in, toks

# Heuristic blend (tunable; calibrate in the evaluation module):
W_SIM, W_MENTION, W_ASPECT = 0.50, 0.25, 0.25
SIM_FULL = 0.45          # cosine similarity that counts as "fully similar" to the product anchor


def relevance_scores(texts: list[str], text_emb: np.ndarray, anchor_emb: np.ndarray, query: str) -> list[float]:
    """Relevance of each review to the product = embedding similarity to product anchors
    + whether the product name is mentioned + whether a product-aspect word appears."""
    if len(texts) == 0:
        return []
    sim = (text_emb @ anchor_emb.T).max(axis=1)
    q = set(toks(query))
    out = []
    for t, s in zip(texts, sim):
        mention = len(q & set(toks(t))) / len(q) if q else 0.0
        aspect = 1.0 if aspects_in(t) else 0.0
        score = W_SIM * min(1.0, max(float(s), 0.0) / SIM_FULL) + W_MENTION * mention + W_ASPECT * aspect
        out.append(round(float(min(score, 1.0)), 4))
    return out
