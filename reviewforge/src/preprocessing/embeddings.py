"""Embedding backends. Real semantic embeddings need `pip install sentence-transformers`;
without it we fall back to a deterministic lexical hashing embedder so everything still runs."""
import math
import zlib
from collections import Counter
import numpy as np
from ..logger import get_logger
from .lexicon import EN_STOP, toks

log = get_logger("embeddings")
_CACHE: dict = {}


class HashingEmbedder:
    name = "hashing-fallback"

    def __init__(self, dim=1024, note=""):
        self.dim = dim
        self.note = note or "sentence-transformers unavailable - using lexical hashing embeddings"

    def encode(self, texts):
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            w = [x for x in toks(t) if x not in EN_STOP]
            feats = Counter(w)
            feats.update({f"{a}_{b}": 0.6 for a, b in zip(w, w[1:])})
            for f, c in feats.items():
                h = zlib.crc32(f.encode())
                out[i, h % self.dim] += (1.0 if (h >> 16) & 1 else -1.0) * (1 + math.log(max(c, 1)))
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        norms[norms == 0] = 1
        return out / norms


class SentenceTransformerEmbedder:
    def __init__(self, model_name):
        from sentence_transformers import SentenceTransformer     # heavy import, done lazily
        self.model = SentenceTransformer(model_name)
        self.name, self.note = model_name, ""

    def encode(self, texts):
        return np.asarray(self.model.encode(list(texts), batch_size=64, normalize_embeddings=True,
                                            show_progress_bar=False), dtype=np.float32)


def get_embedder(model_name: str, progress=None):
    if model_name in _CACHE:
        return _CACHE[model_name]
    if progress:
        progress(f"Loading embedding model {model_name.split('/')[-1]} (first run downloads it)…")
    try:
        emb = SentenceTransformerEmbedder(model_name)
    except Exception as e:                                         # noqa: BLE001
        log.warning("falling back to hashing embedder: %s: %s", type(e).__name__, e)
        emb = HashingEmbedder(note=f"{type(e).__name__}: install sentence-transformers for semantic embeddings")
    _CACHE[model_name] = emb
    return emb
