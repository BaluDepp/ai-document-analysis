"""Text embeddings.

Two backends, same interface:
  * "fastembed" - real neural sentence embeddings (BAAI/bge-small-en-v1.5, runs locally, no API key).
                  Install with: pip install -r requirements-embeddings.txt
  * "hash"      - dependency-free hashed bag-of-words vectors. Works out of the box, weaker semantics.
`EMBEDDING_BACKEND=auto` uses fastembed when installed, otherwise hash.
The backend used is stored on the Document so queries are always embedded the same way as its chunks.
"""
import logging
import math
import re
import zlib
from collections import Counter

from django.conf import settings

logger = logging.getLogger(__name__)
HASH_DIM = 1024
_STOP = set("""a an and are as at be been but by can could did do does for from had has have he her his how i if in into is it its
may might more most no not of on or our she should so some such than that the their them then there these they this those to
was we were what when where which while who why will with would you your about also any each other""".split())
_fast_model = None

def _stem(w):
    for suf in ("ingly", "ing", "edly", "ed", "es", "s", "ly"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w

def _tokens(text):
    return [_stem(t) for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP and len(t) > 1]

def _hash_embed(texts):
    out = []
    for text in texts:
        toks = _tokens(text)
        feats = Counter(toks) + Counter(f"{a}_{b}" for a, b in zip(toks, toks[1:]))
        vec = [0.0] * HASH_DIM
        for f, c in feats.items():
            vec[zlib.crc32(f.encode()) % HASH_DIM] += 1 + math.log(c)
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        out.append([round(v / norm, 5) for v in vec])
    return out

def _fastembed(texts):
    global _fast_model
    from fastembed import TextEmbedding
    if _fast_model is None:
        _fast_model = TextEmbedding(model_name=settings.FASTEMBED_MODEL)
    return [[round(float(x), 5) for x in v] for v in _fast_model.embed(texts)]

def resolve_backend():
    pref = settings.EMBEDDING_BACKEND
    if pref == "hash":
        return "hash"
    try:
        import fastembed  # noqa: F401
        return "fastembed"
    except ImportError:
        if pref == "fastembed":
            raise
        return "hash"

def embed(texts, backend):
    return _fastembed(texts) if backend == "fastembed" else _hash_embed(texts)

def embed_chunks(texts):
    """Embed document chunks; falls back to the hash backend if the neural model can't load."""
    backend = resolve_backend()
    if backend == "fastembed":
        try:
            return _fastembed(texts), "fastembed"
        except Exception:
            logger.warning("fastembed failed; falling back to hash embeddings", exc_info=True)
    return _hash_embed(texts), "hash"
