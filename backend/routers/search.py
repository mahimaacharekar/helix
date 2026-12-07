"""
routers/search.py — POST /search/ endpoint with API response caching.

Responsibilities:
  - Validate the request (Pydantic handles this upstream).
  - Check the in-process API cache before running the pipeline.
  - Run the full retrieval → synthesis pipeline on cache miss.
  - Store the result in the cache before returning.
  - Return structured error responses (400 / 500).
  - Expose GET /search/health for liveness checks.

No business logic lives here; this is a thin coordination layer.
"""
from __future__ import annotations

import traceback

from fastapi import APIRouter, HTTPException

from models.schemas import SearchRequest
from retrieval.pipeline import retrieve_papers
from modes.router import apply_mode
from utils.api_cache import get as cache_get, put as cache_put, stats as cache_stats
from utils.observability import get_logger, log_cache_hit, RequestTimer
from retrieval.vector_store import get_store
from retrieval.embedder import current_model

logger = get_logger(__name__)
router = APIRouter()


@router.post("/")
async def search(request: SearchRequest):
    """
    Retrieve academic papers for *request.query* and synthesize them
    through the requested output mode.

    Returns:
        {
            "papers":   [...],
            "research": "markdown string or dict",
            "cached":   true | false
        }
    """
    q    = request.query
    mode = request.mode or "executive"
    yf   = request.year_from
    mc   = request.min_citations or 0
    tk   = request.top_k or 5

    # ── Cache lookup ────────────────────────────────────────────────────────
    cached_data, ttl_remaining = cache_get(q, mode, yf, mc, tk)
    if cached_data is not None:
        log_cache_hit(logger, f"{q[:30]}|{mode}", ttl_remaining)
        return {**cached_data, "cached": True}

    # ── Pipeline run ────────────────────────────────────────────────────────
    try:
        with RequestTimer("router.pipeline", logger) as t:
            papers = await retrieve_papers(
                query=q,
                year_from=yf,
                min_citations=mc,
                top_k=tk,
            )
            t.set_meta(n_papers=len(papers))

        # Build the research context string passed to the LLM mode
        research_text = "\n\n".join(
            f"Title: {p.get('title', '')}\nAbstract: {p.get('abstract', '')}"
            for p in papers
        ) or "No papers found."

        with RequestTimer(f"mode.{mode}", logger) as t:
            formatted_output = await apply_mode(mode, research_text, q)
            t.set_meta(mode=mode, output_len=len(str(formatted_output)))

        response = {"papers": papers, "research": formatted_output}
        
        # ── Terminal Debugging ───────────────
        print(f"\n[SEARCH] query='{q[:50]}...' mode={mode}")
        print(f"[SEARCH] results: {len(papers)} papers found, synthesis length: {len(str(formatted_output))}")
        # ─────────────────────────────────────

        # ── Cache store ─────────────────────────────────────────────────────
        cache_key = cache_put(q, mode, yf, mc, tk, response)
        if cache_key:
            logger.info(
                f"[api.cache] STORED  key={cache_key}  mode={mode}  papers={len(papers)}",
                extra={"event": "cache_store", "cache_key": cache_key,
                       "mode": mode, "n_papers": len(papers)},
            )

        return {**response, "cached": False}

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        tb = traceback.format_exc()
        print(tb)
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(exc),
                "type": type(exc).__name__,
                "traceback": tb
            }
        )


@router.get("/health")
def health() -> dict:
    """
    Liveness / readiness health check.

    Returns:
        {
            "status":          "ok",
            "vector_store":    {"size": int},
            "embedding_model": "all-MiniLM-L6-v2",
            "api_cache":       {"total": int, "live": int, "stale": int}
        }
    """
    try:
        store_size = get_store().size
    except Exception:
        store_size = -1

    try:
        emb_model = current_model()
    except Exception:
        emb_model = "unavailable"

    return {
        "status":          "ok",
        "vector_store":    {"size": store_size},
        "embedding_model": emb_model,
        "api_cache":       cache_stats(),
    }
