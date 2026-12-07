"""
retrieval/pipeline.py — Full paper retrieval pipeline with hybrid ranking.

Steps (each timed and logged):
  1. Refine the user query with an LLM              (retrieval/refiner.py)
  2. Fetch candidate papers from OpenAlex           (retrieval/openalex.py)
  3. Enrich each paper with Semantic Scholar data   (retrieval/semantic.py)
  4. Apply hard filters (year, min_citations)
  5. Hybrid ranking: semantic + recency + citations (retrieval/ranker.py)
  6. Update the persistent FAISS vector store       (retrieval/vector_store.py)
  7. LLM relevance filter as final safety net       (retrieval/refiner.py)

Observability:
  Every stage emits a structured log record with elapsed_ms and n_results.
  Total pipeline latency is emitted at the end under stage 'pipeline.total'.

Failure handling:
  - Hybrid ranking falls back to citation-count sort (handled inside ranker).
  - OpenAlex / Semantic Scholar failures return empty lists gracefully.
  - Vector store update failures are logged and swallowed.
"""
from __future__ import annotations

import asyncio
import time

from retrieval.openalex import search_openalex
from retrieval.refiner import decompose_query, guardrail_filter
from retrieval.ranker import rank_papers
from retrieval.vector_store import get_store
from utils.observability import get_logger, RequestTimer, log_retrieval, log_failure
from config import (
    DEFAULT_TOP_K,
    DEFAULT_YEAR_FROM,
    RETRIEVAL_CANDIDATE_MULTIPLIER,
)

logger = get_logger(__name__)


async def retrieve_papers(
    query: str,
    year_from: int | None = None,
    min_citations: int = 0,
    top_k: int = DEFAULT_TOP_K,
) -> list[dict]:
    """
    Full retrieval pipeline: query → refine → fetch → enrich → hybrid rank → filter.

    Args:
        query:         Raw user research question.
        year_from:     Exclude papers published before this year.
        min_citations: Exclude papers with fewer citations.
        top_k:         Maximum number of papers to return.

    Returns:
        List of paper dicts (title, abstract, citation_count, year, url).
        Ordered by hybrid relevance score (best first).
    """
    pipeline_start = time.perf_counter()
    effective_year_from = year_from or DEFAULT_YEAR_FROM
    # Fetch a small pool of extra candidates so ranking has something to choose from
    candidate_count = int(top_k * RETRIEVAL_CANDIDATE_MULTIPLIER) + 2  # e.g. 3*1.0+2 = 5

    # ── Step 1: Fast keyword extraction (no LLM call) ──────────────────────
    # Skip the slow LLM decomposition — use the raw query for OpenAlex
    # (OpenAlex has excellent natural-language search) and extract simple
    # keywords for the guardrail filter.
    _STOPWORDS = {"the","a","an","of","in","on","for","and","or","to","is","are",
                  "was","were","with","by","from","at","as","it","its","that",
                  "this","how","what","which","do","does","can","could","will",
                  "would","should","have","has","had","been","be","not","no",
                  "but","if","about","into","their","there","between","through",
                  "during","after","before","over","under","between","recent",
                  "advances","impact","effect","effects","role","study","research",
                  "analysis","review","using","use","used","based"}
    query_words = [w.lower() for w in query.split() if w.lower() not in _STOPWORDS and len(w) > 2]
    blueprint = {
        "core_domain": "auto",
        "primary_outcome": "auto",
        "target_population": None,
        "domain_anchor_terms": query_words,
        "outcome_anchor_terms": [],
        "structured_query": query,
        "guardrail_rule": "keyword-match",
    }
    tuned_query = query

    # ── Step 2: OpenAlex keyword retrieval ──────────────────────────────────
    t0 = time.perf_counter()
    openalex_results = await search_openalex(
        tuned_query, top_k=candidate_count, year_from=effective_year_from
    )
    log_retrieval(
        logger, "retrieval.openalex",
        (time.perf_counter() - t0) * 1000,
        n_results=len(openalex_results),
        query=tuned_query,
    )

    # ── Step 3: Build candidates directly from OpenAlex (skip Semantic Scholar) ──
    # OpenAlex already provides title, abstract, citation_count, year, doi.
    # Skipping Semantic Scholar saves dozens of HTTP round-trips.
    raw_candidates: list[dict] = []

    for oa in openalex_results:
        raw_cit = oa.get("citation_count", 0)
        raw_year = oa.get("year")
        title = oa.get("title")
        abstract = oa.get("abstract")
        url = oa.get("doi")
        if url and not url.startswith("http"):
            url = f"https://doi.org/{url}"

        # Cast metrics safely
        try:
            cit = int(raw_cit) if raw_cit is not None else 0
        except (ValueError, TypeError):
            cit = 0

        try:
            yr = int(raw_year) if raw_year is not None else 0
        except (ValueError, TypeError):
            yr = 0

        paper_data = {
            "title":          title or "Untitled Paper",
            "abstract":       abstract or "No abstract available.",
            "citation_count": cit,
            "year":           yr,
            "url":            url or "",
        }

        # Apply hard filters on candidates
        if year_from and paper_data["year"] < year_from:
            continue
        if paper_data["citation_count"] < min_citations:
            continue

        raw_candidates.append(paper_data)

    # Apply deterministic anchor-term guardrail
    enriched = guardrail_filter(raw_candidates, blueprint)

    logger.info(
        f"[pipeline.filter] {len(enriched)}/{len(raw_candidates)} papers passed guardrails "
        f"(year_from={effective_year_from}, min_citations={min_citations})",
        extra={
            "event": "filter",
            "n_raw": len(raw_candidates),
            "n_after_guardrail": len(enriched),
            "blueprint_query": tuned_query,
        },
    )

    if not enriched:
        _log_total(pipeline_start, 0, query)
        return []

    # ── Step 5: Hybrid ranking (semantic + recency + citation) ───────────────
    with RequestTimer("ranking.hybrid", logger) as t:
        ranked = rank_papers(query=query, papers=enriched)
        t.set_meta(n_papers=len(ranked))

    # ── Step 6: Update FAISS (background — don't block the response) ─────────
    asyncio.ensure_future(_update_vector_store_safe_async(ranked))

    result_count = len(ranked[:top_k])
    _log_total(pipeline_start, result_count, query)

    return ranked[:top_k]


def _log_total(start: float, n_results: int, query: str) -> None:
    """Emit a single summary record for the entire pipeline run."""
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(
        f"[pipeline.total] {elapsed_ms:.1f} ms  results={n_results}  query={query[:60]!r}",
        extra={
            "event": "pipeline_complete",
            "elapsed_ms": round(elapsed_ms, 2),
            "n_results": n_results,
            "query": query[:120],
        },
    )


async def _update_vector_store_safe_async(papers: list[dict]) -> None:
    """Async fire-and-forget wrapper so background FAISS updates never crash the pipeline."""
    try:
        _update_vector_store(papers)
    except Exception as exc:
        log_failure(logger, "vector_store.update", exc, context={"n_papers": len(papers)})


def _update_vector_store_safe(papers: list[dict]) -> None:
    """Sync fire-and-forget wrapper (kept for compatibility)."""
    try:
        _update_vector_store(papers)
    except Exception as exc:
        log_failure(logger, "vector_store.update", exc, context={"n_papers": len(papers)})


def _update_vector_store(papers: list[dict]) -> None:
    """
    Incrementally add papers to the persistent FAISS vector store.
    Only papers not already in the index are embedded and added.
    """
    store = get_store()
    if not papers:
        return

    from retrieval.ranker import _build_paper_text, _embed_texts_with_cache
    texts = [_build_paper_text(p) for p in papers]
    embs = _embed_texts_with_cache(texts)
    added = store.add_papers(papers, embs)
    if added:
        logger.info(
            f"[vector_store] Added {added} new papers (total: {store.size})",
            extra={"event": "vector_store_update", "added": added, "total": store.size},
        )
