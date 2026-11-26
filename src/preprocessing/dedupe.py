import numpy as np


def cluster_duplicates(emb: np.ndarray, threshold: float, chunk: int = 512) -> list[int]:
    """Union-find over all pairs with cosine similarity >= threshold (embeddings must be L2-normalised).
    Returns a cluster label (root index) per row."""
    n = len(emb)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i0 in range(0, n, chunk):
        sims = emb[i0:i0 + chunk] @ emb.T
        rows, cols = np.where(sims >= threshold)
        for r, c in zip(rows, cols):
            i = i0 + int(r)
            if c > i:
                a, b = find(i), find(int(c))
                if a != b:
                    parent[b] = a
    return [find(i) for i in range(n)]
