"""
main.py — FastAPI application entry point.

Run with:
    uvicorn main:app --reload              # development
    uvicorn main:app --workers 4           # production (single-worker only for in-process cache)

Startup sequence:
  1. Logging configured via utils.observability (before any other import logs)
  2. API cache stale entries pruned
  3. Routers mounted
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Logging must be imported FIRST so its root-logger configuration takes effect
# before any other module emits log records.
from utils.observability import get_logger           # noqa: E402  (intentional ordering)
from routers import search
from config import CORS_ORIGINS
from utils.api_cache import invalidate as prune_cache

logger = get_logger("helix.main")

app = FastAPI(
    title="Helix — AI Research Assistant",
    description=(
        "Retrieve and synthesize academic papers via OpenAlex + Semantic Scholar. "
        "Hybrid retrieval: keyword search + semantic embeddings + LLM re-ranking."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

app.include_router(search.router, prefix="/search", tags=["Search"])


@app.on_event("startup")
async def _startup() -> None:
    pruned = prune_cache()
    logger.info(
        f"[startup] Helix v2.0.0 ready. Pruned {pruned} stale cache entries.",
        extra={"event": "startup", "pruned_cache_entries": pruned},
    )