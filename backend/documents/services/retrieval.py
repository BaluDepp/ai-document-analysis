import numpy as np
from .embeddings import embed

def top_chunks(document, query, k=6):
    """Vector search: return the k chunks most similar to `query`, in document order.
    Result: list of (DocumentChunk, score). Only ever searches this document's chunks."""
    chunks = list(document.chunks.all())
    if not chunks:
        return []
    with_vec = [c for c in chunks if c.embedding]
    if not with_vec:
        return [(c, 0.0) for c in chunks[:k]]
    q = np.array(embed([query], document.embedding_model or "hash")[0], dtype=np.float32)
    mat = np.array([c.embedding for c in with_vec], dtype=np.float32)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9
    q /= np.linalg.norm(q) + 1e-9
    scores = mat @ q
    best = np.argsort(-scores)[:k]
    picked = sorted(((with_vec[i], float(scores[i])) for i in best), key=lambda t: t[0].chunk_index)
    return picked
