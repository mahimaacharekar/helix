"""
retrieval/cache.py — Persistent disk cache for text → embedding mappings.

Why cache embeddings?
  - The embedding model takes ~50ms per sentence on CPU.
  - The same paper abstract may appear across multiple queries.
  - Caching prevents redundant computation across requests and server restarts.

Storage format:
  Pickle file at DATA_DIR/embedding_cache.pkl
  Structure: dict[str, np.ndarray]
    key:   SHA-256 hex digest of the normalised text (lowercase, stripped)
    value: float32 ndarray of shape (EMBEDDING_DIM,) — already L2-normalised

Thread safety:
  The cache is loaded into memory at first access (lazy) and written to disk
  after every batch update. Fine for single-process FastAPI; if you move to
  multi-worker, replace with Redis or SQLite.
"""
from __future__ import annotations

import hashlib
import logging
import pickle
from pathlib import Path

import numpy as np

from config import EMBEDDING_CACHE_PATH, DATA_DIR

logger = logging.getLogger(__name__)

# ─── In-process cache dict (populated from disk on first access) ───────────────
_cache: dict[str, np.ndarray] | None = None


def _load() -> dict[str, np.ndarray]:
    """Load cache from disk, returning an empty dict if the file doesn't exist."""
    global _cache
    if _cache is not None:
        return _cache
    if EMBEDDING_CACHE_PATH.exists():
        try:
            with open(EMBEDDING_CACHE_PATH, "rb") as f:
                _cache = pickle.load(f)
            logger.info(f"[Cache] Loaded {len(_cache)} cached embeddings.")
        except Exception as exc:
            logger.warning(f"[Cache] Failed to load cache ({exc}), starting fresh.")
            _cache = {}
    else:
        _cache = {}
    return _cache


def _save(cache: dict[str, np.ndarray]) -> None:
    """Persist the cache dict to disk."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        with open(EMBEDDING_CACHE_PATH, "wb") as f:
            pickle.dump(cache, f, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception as exc:
        logger.error(f"[Cache] Failed to save cache: {exc}")


def _hash(text: str) -> str:
    """Deterministic SHA-256 key for a text string."""
    return hashlib.sha256(text.lower().strip().encode()).hexdigest()


# ─── Public API ────────────────────────────────────────────────────────────────

def get(text: str) -> np.ndarray | None:
    """Return a cached embedding, or None if not found."""
    return _load().get(_hash(text))


def get_many(texts: list[str]) -> dict[str, np.ndarray | None]:
    """
    Batch lookup.

    Returns:
        dict mapping each text to its cached embedding (or None if missing).
    """
    cache = _load()
    return {t: cache.get(_hash(t)) for t in texts}


def put_many(text_embedding_pairs: list[tuple[str, np.ndarray]]) -> None:
    """
    Store a batch of (text, embedding) pairs and flush to disk.

    Args:
        text_embedding_pairs: List of (raw_text, float32_ndarray) tuples.
    """
    cache = _load()
    for text, emb in text_embedding_pairs:
        cache[_hash(text)] = emb
    _save(cache)
    logger.debug(f"[Cache] Saved {len(text_embedding_pairs)} new embeddings (total: {len(cache)}).")


def size() -> int:
    """Return the number of entries currently in the cache."""
    return len(_load())


def clear() -> None:
    """Wipe the in-memory and on-disk cache (useful for testing / full rebuild)."""
    global _cache
    _cache = {}
    if EMBEDDING_CACHE_PATH.exists():
        EMBEDDING_CACHE_PATH.unlink()
    logger.info("[Cache] Cache cleared.")
