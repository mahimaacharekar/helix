"""
retrieval/embedder.py — Model-agnostic embedding layer.

Architecture
────────────
EmbedderBackend (Protocol)
  └── SentenceTransformerBackend   ← current default (all-MiniLM-L6-v2)
  └── [future] OpenAIEmbedBackend  ← text-embedding-3-small
  └── [future] FastEmbedBackend    ← qdrant/fastembed for GGUF models
  └── [future] CohereEmbedBackend

The module-level singleton is a SentenceTransformerBackend.
Callers use encode() / encode_one() and never import the backend class directly.
Swapping the backend only changes _BACKEND_CLS and requires zero upstream changes.

Batching
────────
Large lists of texts are chunked into batches of EMBEDDING_BATCH_SIZE before
being passed to the underlying model. This bounds peak GPU/CPU memory and
allows progress logging for long jobs.

Timing
──────
Every encode() call is timed and logged via utils.observability.log_embedding,
including cache-hit ratio tracking.

L2 normalisation
────────────────
All outputs are L2-normalised so cosine similarity = dot product, as required
by FAISS IndexFlatIP.
"""
from __future__ import annotations

import logging
import time
from typing import Protocol, runtime_checkable

import numpy as np
from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL, EMBEDDING_DIM, EMBEDDING_BATCH_SIZE
from utils.observability import get_logger

logger = get_logger(__name__)


# ─── EmbedderBackend Protocol ─────────────────────────────────────────────────

@runtime_checkable
class EmbedderBackend(Protocol):
    """
    Structural protocol for embedding backends.

    Any class implementing encode_batch() satisfies this protocol automatically.

    To add a new backend:
      1. Create a class with encode_batch(texts) → np.ndarray
      2. Change _BACKEND_CLS below to your class
      3. Zero changes needed in ranker.py, cache.py, or pipeline.py
    """

    model_name: str   # human-readable identifier for logging

    def encode_batch(self, texts: list[str]) -> np.ndarray:
        """
        Encode *texts* into L2-normalised float32 vectors.

        Args:
            texts: Non-empty list of strings (sanitised by caller).

        Returns:
            np.ndarray of shape (len(texts), embedding_dim), dtype=float32,
            each row L2-normalised.
        """
        ...


# ─── Concrete backend: SentenceTransformer ────────────────────────────────────

class SentenceTransformerBackend:
    """
    Embedding backend using the sentence-transformers library.

    FUTURE SWAP: Replace with OpenAIEmbedBackend for text-embedding-3-small.
    The encode_batch signature is identical — only this class changes.
    """

    model_name: str = EMBEDDING_MODEL

    def __init__(self) -> None:
        logger.info(f"[Embedder] Loading model '{self.model_name}'...")
        self._model = SentenceTransformer(self.model_name)
        logger.info(f"[Embedder] Model '{self.model_name}' ready.")

    def encode_batch(self, texts: list[str]) -> np.ndarray:
        return self._model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
            batch_size=EMBEDDING_BATCH_SIZE,
        ).astype(np.float32)


# ─── Module-level singleton ────────────────────────────────────────────────────

_backend: SentenceTransformerBackend | None = None

def _get_backend() -> SentenceTransformerBackend:
    """Lazy-initialise and return the global embedding backend."""
    global _backend
    if _backend is None:
        _backend = SentenceTransformerBackend()
    return _backend


# ─── Public API ────────────────────────────────────────────────────────────────

def encode(texts: list[str], *, _cache_hits: int = 0) -> np.ndarray:
    """
    Encode *texts* into L2-normalised float32 vectors, in batches.

    Args:
        texts:        List of strings to embed. Empty strings become " ".
        _cache_hits:  Number of texts already satisfied from cache (for logging).

    Returns:
        np.ndarray of shape (len(texts), EMBEDDING_DIM), dtype=float32.
    """
    sanitised = [t.strip() if t and t.strip() else " " for t in texts]
    backend = _get_backend()

    t0 = time.perf_counter()
    result = backend.encode_batch(sanitised)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    # Log embedding timing + cache-hit ratio
    from utils.observability import log_embedding
    log_embedding(
        logger,
        elapsed_ms,
        n_texts=len(texts) + _cache_hits,   # total originally requested
        cache_hits=_cache_hits,
        model=backend.model_name,
    )

    return result


def encode_one(text: str) -> np.ndarray:
    """
    Convenience wrapper: encode a single string.

    Returns:
        np.ndarray of shape (EMBEDDING_DIM,), dtype=float32, L2-normalised.
    """
    return encode([text])[0]


def embedding_dim() -> int:
    """Return the dimensionality of the backend's output vectors."""
    return EMBEDDING_DIM


def current_model() -> str:
    """Return the name of the currently loaded embedding model."""
    return _get_backend().model_name
