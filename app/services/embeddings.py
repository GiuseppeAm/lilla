"""Local sentence embeddings for semantic relevance (locked decision: GDPR-local).

Runs through fastembed/ONNX rather than sentence-transformers/torch: same model, same
vectors, but ~200MB of dependencies instead of ~1GB — chosen so the Railway deployment
(Phase 7) stays viable.

The model is loaded lazily and kept as a module-level singleton: it costs ~1s and ~200MB
of RSS on first use, so importing this module must stay free. Nothing here talks to a
third party — the whole point of embedding locally is that CV-derived text never leaves
the machine (guardrail #5).
"""

from __future__ import annotations

import math

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

_embedder = None


def _get_embedder():
    global _embedder
    if _embedder is None:
        from fastembed import TextEmbedding

        _embedder = TextEmbedding(model_name=MODEL_NAME)
    return _embedder


def embed(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts. Returns plain lists so they're JSON-storable."""
    if not texts:
        return []
    return [vec.tolist() for vec in _get_embedder().embed(texts)]


def embed_one(text: str) -> list[float]:
    return embed([text])[0]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
