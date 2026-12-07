"""
retrieval/vector_store.py — FAISS-backed persistent vector store.

Purpose:
  Maintain a growing corpus of paper embeddings across server restarts.
  New papers discovered during retrieval are added incrementally.
  The full index can be rebuilt (e.g. after clearing the cache).

Storage layout (under DATA_DIR/):
  faiss_index.bin       — FAISS IndexFlatIP (inner product on L2-normed vecs = cosine)
  vector_metadata.pkl   — dict[int, dict]: FAISS row ID → paper metadata
                          (title, abstract, citation_count, year, url, doi_hash)

Design notes:
  - IndexFlatIP gives exact nearest-neighbour search. For <100k papers this is
    fast enough (sub-ms for 10k vectors). Switch to IndexIVFFlat if scaling.
  - We use the paper's SHA-256(title+year) as a deduplication key so the same
    paper is never indexed twice.
  - This store is NOT on the hot retrieval path. The hybrid ranker works on the
    small candidate batch from OpenAlex (no FAISS search needed there). This
    store supports corpus-level search and future feature expansion.
"""
from __future__ import annotations

import hashlib
import logging
import pickle
from pathlib import Path

import faiss
import numpy as np

from config import (
    DATA_DIR,
    EMBEDDING_DIM,
    FAISS_INDEX_PATH,
    VECTOR_METADATA_PATH,
)

logger = logging.getLogger(__name__)


def _paper_key(paper: dict) -> str:
    """Deterministic dedup key: SHA-256 of (title + str(year))."""
    raw = f"{(paper.get('title') or '').lower().strip()}{paper.get('year', '')}"
    return hashlib.sha256(raw.encode()).hexdigest()


class VectorStore:
    """
    Persistent FAISS vector store for academic papers.

    Usage:
        store = VectorStore()
        store.add_papers(papers, embeddings)       # incremental update
        results = store.search(query_embedding, k) # corpus-level search
        store.rebuild(papers_list, embeddings)     # full index rebuild
    """

    def __init__(self) -> None:
        self._index: faiss.IndexFlatIP | None = None
        self._metadata: dict[int, dict] = {}         # FAISS row_id → paper dict
        self._key_to_id: dict[str, int] = {}         # dedup_key → FAISS row_id
        self._load()

    # ──────────────────────────────────────────────────────────────────────────
    # Persistence
    # ──────────────────────────────────────────────────────────────────────────

    def _load(self) -> None:
        """Load index and metadata from disk (no-op if files don't exist)."""
        if FAISS_INDEX_PATH.exists() and VECTOR_METADATA_PATH.exists():
            try:
                self._index = faiss.read_index(str(FAISS_INDEX_PATH))
                with open(VECTOR_METADATA_PATH, "rb") as f:
                    saved = pickle.load(f)
                self._metadata = saved["metadata"]
                self._key_to_id = saved["key_to_id"]
                logger.info(
                    f"[VectorStore] Loaded index with {self._index.ntotal} vectors."
                )
            except Exception as exc:
                logger.warning(f"[VectorStore] Load failed ({exc}), starting fresh.")
                self._reset()
        else:
            self._reset()

    def _reset(self) -> None:
        """Initialise a blank FAISS index."""
        self._index = faiss.IndexFlatIP(EMBEDDING_DIM)
        self._metadata = {}
        self._key_to_id = {}

    def save(self) -> None:
        """Persist index and metadata to disk."""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        try:
            faiss.write_index(self._index, str(FAISS_INDEX_PATH))
            with open(VECTOR_METADATA_PATH, "wb") as f:
                pickle.dump(
                    {"metadata": self._metadata, "key_to_id": self._key_to_id},
                    f,
                    protocol=pickle.HIGHEST_PROTOCOL,
                )
            logger.debug(
                f"[VectorStore] Saved {self._index.ntotal} vectors to disk."
            )
        except Exception as exc:
            logger.error(f"[VectorStore] Save failed: {exc}")

    # ──────────────────────────────────────────────────────────────────────────
    # Index operations
    # ──────────────────────────────────────────────────────────────────────────

    def add_papers(
        self, papers: list[dict], embeddings: np.ndarray
    ) -> int:
        """
        Add new papers to the index (skips duplicates).

        Args:
            papers:     List of paper dicts.
            embeddings: float32 ndarray of shape (len(papers), EMBEDDING_DIM).

        Returns:
            Number of NEW vectors actually added.
        """
        new_papers: list[dict] = []
        new_embs: list[np.ndarray] = []

        for paper, emb in zip(papers, embeddings):
            key = _paper_key(paper)
            if key not in self._key_to_id:
                new_papers.append(paper)
                new_embs.append(emb)

        if not new_papers:
            return 0

        batch = np.stack(new_embs).astype(np.float32)
        start_id = self._index.ntotal
        self._index.add(batch)

        for i, paper in enumerate(new_papers):
            row_id = start_id + i
            key = _paper_key(paper)
            self._metadata[row_id] = paper
            self._key_to_id[key] = row_id

        self.save()
        logger.info(f"[VectorStore] Added {len(new_papers)} new papers (total: {self._index.ntotal}).")
        return len(new_papers)

    def search(
        self, query_embedding: np.ndarray, k: int = 10
    ) -> list[tuple[float, dict]]:
        """
        Find the k most similar papers to *query_embedding*.

        Args:
            query_embedding: float32 ndarray of shape (EMBEDDING_DIM,).
            k:               Number of results to return.

        Returns:
            List of (cosine_similarity, paper_dict) sorted descending by score.
            Returns [] if the index is empty.
        """
        if self._index.ntotal == 0:
            return []

        k = min(k, self._index.ntotal)
        query = query_embedding.reshape(1, -1).astype(np.float32)
        distances, indices = self._index.search(query, k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx >= 0 and idx in self._metadata:
                results.append((float(dist), self._metadata[idx]))

        return results

    def rebuild(self, papers: list[dict], embeddings: np.ndarray) -> None:
        """
        Wipe the existing index and build fresh from *papers* + *embeddings*.
        Useful after a cache clear or data migration.
        """
        self._reset()
        if papers:
            self.add_papers(papers, embeddings)
        logger.info("[VectorStore] Full index rebuild complete.")

    # ──────────────────────────────────────────────────────────────────────────
    # Introspection
    # ──────────────────────────────────────────────────────────────────────────

    @property
    def size(self) -> int:
        """Number of vectors currently in the index."""
        return self._index.ntotal if self._index else 0


# ─── Module-level singleton ────────────────────────────────────────────────────
# Shared across all requests in the same process.
_store: VectorStore | None = None


def get_store() -> VectorStore:
    """Return the shared VectorStore instance, initialising it on first call."""
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
