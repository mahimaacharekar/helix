"""
retrieval/ranker.py — Hybrid weighted ranking for candidate papers.

Scoring Formula
───────────────
  Final Score = W_s * semantic_similarity
              + W_r * recency_score
              + W_c * citation_score

Where (defaults from config):
  W_s = 0.6  (semantic cosine similarity between query and paper)
  W_r = 0.2  (recency: linear decay from CURRENT_YEAR over RECENCY_DECAY_YEARS)
  W_c = 0.2  (citation impact: log-normalised within the candidate batch)

Weight adjustment when citation data is unavailable:
  If ALL papers in the batch have 0 citations (data missing), W_c is folded
  into W_s proportionally, keeping W_r intact:
    W_s' = W_s + W_c          → e.g. 0.6 + 0.2 = 0.8
    W_c' = 0

Embedding flow:
  1. embed_for_ranking() is called with the raw query and candidate papers.
  2. Cache is checked first; only uncached texts are sent to the model.
  3. New embeddings are written back to the cache.
  4. Cosine similarities are computed as dot products (vectors are L2-normalised).

Failure modes:
  - If embedding FAILS for any reason, rank_papers() falls back to pure
    citation-count ordering and logs the error.
  - Missing year / citation fields are handled with 0-score defaults.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field

import numpy as np

from retrieval import embedder, cache as emb_cache
from utils.observability import get_logger, log_similarity_scores
from config import (
    WEIGHT_SEMANTIC,
    WEIGHT_RECENCY,
    WEIGHT_CITATION,
    RECENCY_DECAY_YEARS,
    CURRENT_YEAR,
)

logger = get_logger(__name__)


# ─── Data types ────────────────────────────────────────────────────────────────

@dataclass
class ScoredPaper:
    paper: dict
    semantic_score: float = 0.0
    recency_score: float = 0.0
    citation_score: float = 0.0
    final_score: float = 0.0
    scores: dict = field(default_factory=dict)


# ─── Score component calculators ──────────────────────────────────────────────

def _recency_score(year: int | None) -> float:
    """
    Linear recency decay.
    Papers published this year → 1.0
    Papers published RECENCY_DECAY_YEARS ago or earlier → 0.0
    """
    if not year:
        return 0.0
    age = CURRENT_YEAR - year
    return max(0.0, 1.0 - age / RECENCY_DECAY_YEARS)


def _citation_scores(papers: list[dict]) -> list[float]:
    """
    Log-normalised citation scores within the candidate batch.

    log1p(citations) / log1p(max_citations) ensures:
      - The top paper always scores 1.0
      - 0-citation papers score 0.0
      - The scale is compressed to avoid extreme outlier dominance
    """
    counts = [p.get("citation_count", 0) or 0 for p in papers]
    max_count = max(counts) if counts else 0
    if max_count == 0:
        return [0.0] * len(papers)
    log_max = math.log1p(max_count)
    return [math.log1p(c) / log_max for c in counts]

import re

def _clean_text(text: str) -> str:
    if not text:
        return ""
    
    # Remove anything inside square brackets
    text = re.sub(r"\[.*?\]", "", text)
    
    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def _build_paper_text(paper: dict) -> str:
    """Concatenate cleaned title + abstract for embedding."""
    title = _clean_text(paper.get("title") or "")
    abstract = _clean_text(paper.get("abstract") or "")
    return f"{title}. {abstract}".strip()


# ─── Embedding with cache ──────────────────────────────────────────────────────

def _embed_texts_with_cache(texts: list[str]) -> np.ndarray:
    """
    Return embeddings for *texts*, using the disk cache where possible.

    Passes the cache-hit count to encode() so the log_embedding record
    reflects the true cache efficiency.

    Returns:
        float32 ndarray of shape (len(texts), EMBEDDING_DIM)
    """
    cached = emb_cache.get_many(texts)
    uncached_indices = [i for i, t in enumerate(texts) if cached[t] is None]
    cache_hits = len(texts) - len(uncached_indices)

    if uncached_indices:
        uncached_texts = [texts[i] for i in uncached_indices]
        # Pass total n_texts and cache_hits so log_embedding shows the full picture
        new_embs = embedder.encode(uncached_texts, _cache_hits=cache_hits)
        emb_cache.put_many(list(zip(uncached_texts, new_embs)))
        for list_idx, emb in zip(uncached_indices, new_embs):
            cached[texts[list_idx]] = emb
    else:
        # All cache hits — no model call needed; log at zero ms
        logger.info(
            f"[embedding] 0.0 ms  n={len(texts)}  hits={cache_hits}  new=0",
            extra={"event": "embedding", "elapsed_ms": 0.0,
                   "n_texts": len(texts), "cache_hits": cache_hits, "new_texts": 0},
        )

    return np.stack([cached[t] for t in texts]).astype(np.float32)


# ─── Main ranking function ─────────────────────────────────────────────────────

def rank_papers(
    query: str,
    papers: list[dict],
    w_semantic: float = WEIGHT_SEMANTIC,
    w_recency: float = WEIGHT_RECENCY,
    w_citation: float = WEIGHT_CITATION,
) -> list[dict]:
    """
    Rank *papers* using the hybrid formula, returning them sorted best-first.

    Args:
        query:      Raw user query string (used for semantic similarity).
        papers:     List of paper dicts from the retrieval pipeline.
        w_*:        Weight overrides (useful for testing).

    Returns:
        Sorted list of the same paper dicts (no new fields added, preserves
        data contract with the router). Scores are logged but not surfaced.

    Fallback:
        If embedding fails, returns papers sorted by citation_count descending.
    """
    if not papers:
        return []

    try:
        return _hybrid_rank(query, papers, w_semantic, w_recency, w_citation)
    except Exception as exc:
        logger.error(f"[Ranker] Embedding failed, using citation fallback: {exc}")
        return sorted(papers, key=lambda p: p.get("citation_count", 0), reverse=True)


def _hybrid_rank(
    query: str,
    papers: list[dict],
    w_semantic: float,
    w_recency: float,
    w_citation: float,
) -> list[dict]:
    """Core hybrid ranking logic (separated to allow clean exception handling)."""

    # 1. Build text representations
    paper_texts = [_build_paper_text(p) for p in papers]
    all_texts = [query] + paper_texts

    # 2. Embed everything (query + papers) with cache
    all_embs = _embed_texts_with_cache(all_texts)
    query_emb = all_embs[0]       # shape: (dim,)
    paper_embs = all_embs[1:]     # shape: (n_papers, dim)

    # 3. Semantic similarity: dot product of L2-normalised vectors = cosine sim
    #    Result is in [-1, 1]; clamp to [0, 1] (negative = orthogonal/opposite)
    sem_scores = np.clip(paper_embs @ query_emb, 0.0, 1.0).tolist()

    # 4. Recency scores
    rec_scores = [_recency_score(p.get("year")) for p in papers]

    # 5. Citation scores (log-normalised within batch)
    cit_scores = _citation_scores(papers)

    # 6. Weight adjustment if all citation scores are 0
    all_cit_zero = all(s == 0.0 for s in cit_scores)
    if all_cit_zero:
        # Redistribute citation weight into semantic weight
        eff_w_s = w_semantic + w_citation
        eff_w_r = w_recency
        eff_w_c = 0.0
        logger.debug("[Ranker] No citation data — weight redistributed to semantic.")
    else:
        eff_w_s, eff_w_r, eff_w_c = w_semantic, w_recency, w_citation

    # 7. Compute final hybrid scores
    scored: list[ScoredPaper] = []
    for i, paper in enumerate(papers):
        final = (
            eff_w_s * sem_scores[i]
            + eff_w_r * rec_scores[i]
            + eff_w_c * cit_scores[i]
        )
        sp = ScoredPaper(
            paper=paper,
            semantic_score=round(sem_scores[i], 4),
            recency_score=round(rec_scores[i], 4),
            citation_score=round(cit_scores[i], 4),
            final_score=round(final, 4),
        )
        scored.append(sp)

    # 8. Sort descending by final score
    scored.sort(key=lambda s: s.final_score, reverse=True)

    # 9. Log similarity scores at INFO level (visible in production logs)
    score_records = [
        {
            "title":          sp.paper.get("title"),
            "semantic_score": sp.semantic_score,
            "recency_score":  sp.recency_score,
            "citation_score": sp.citation_score,
            "final_score":    sp.final_score,
        }
        for sp in scored
    ]
    log_similarity_scores(logger, score_records)

    return [sp.paper for sp in scored]
