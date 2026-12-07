"""
utils/api_cache.py — In-process TTL cache for /search/ API responses.

WHY
───
A full retrieval pipeline run (OpenAlex → Semantic Scholar → embedding → LLM)
takes 10–60s. Identical queries (same query + filters) hit all the same APIs
and produce the same result within a few minutes. An in-process TTL cache
eliminates redundant work for repeated requests.

DESIGN
──────
- Key:   SHA-256 of (query, mode, year_from, min_citations, top_k)
         Changing ANY parameter produces a different key.
- Value: (response_dict, expiry_timestamp)
- TTL:   Configurable via API_CACHE_TTL_SECONDS (default: 300s / 5 min).
         Set to 0 to disable.
- Store: Plain dict in process memory — fine for single-process FastAPI.
         Multi-worker: swap for Redis with the same interface.

THREAD SAFETY
─────────────
asyncio is single-threaded within a process. No locking needed.
If you add uvicorn workers (--workers N), use Redis instead.

FUTURE MIGRATION TO REDIS
──────────────────────────
1. Replace _STORE dict with `redis.asyncio.Redis` client.
2. Change get/put to `await redis.get/setex`.
3. Serialise values with json.dumps / json.loads.
4. Zero changes needed in routers/search.py.
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from config import API_CACHE_TTL_SECONDS

# In-process store: cache_key → {"data": ..., "expires_at": float}
_STORE: dict[str, dict] = {}


def _make_key(
    query: str,
    mode: str,
    year_from: int | None,
    min_citations: int,
    top_k: int,
) -> str:
    """
    Deterministic cache key — SHA-256 of all parameters that affect the result.
    Returns a 16-char hex prefix (sufficient for collision resistance at this scale).
    """
    raw = json.dumps(
        {
            "q": query.lower().strip(),
            "m": mode,
            "y": year_from,
            "c": min_citations,
            "k": top_k,
        },
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def get(
    query: str,
    mode: str,
    year_from: int | None,
    min_citations: int,
    top_k: int,
) -> tuple[dict | None, float]:
    """
    Look up a cached response.

    Returns:
        (response_dict, ttl_remaining_seconds)  if cache HIT and not expired
        (None, 0.0)                             if cache MISS or expired
    """
    if API_CACHE_TTL_SECONDS <= 0:
        return None, 0.0

    key = _make_key(query, mode, year_from, min_citations, top_k)
    entry = _STORE.get(key)

    if entry is None:
        return None, 0.0

    now = time.monotonic()
    if now >= entry["expires_at"]:
        del _STORE[key]
        return None, 0.0

    return entry["data"], entry["expires_at"] - now


def put(
    query: str,
    mode: str,
    year_from: int | None,
    min_citations: int,
    top_k: int,
    data: dict[str, Any],
) -> str:
    """
    Store a response dict in the cache.

    Returns:
        The cache key (for logging).
    """
    if API_CACHE_TTL_SECONDS <= 0:
        return ""

    key = _make_key(query, mode, year_from, min_citations, top_k)
    _STORE[key] = {
        "data":       data,
        "expires_at": time.monotonic() + API_CACHE_TTL_SECONDS,
    }
    return key


def invalidate() -> int:
    """
    Remove all expired entries. Returns the number of entries pruned.
    Call periodically (e.g. on startup) to prevent unbounded memory growth.
    """
    now = time.monotonic()
    stale = [k for k, v in _STORE.items() if now >= v["expires_at"]]
    for k in stale:
        del _STORE[k]
    return len(stale)


def stats() -> dict[str, int]:
    """Return current cache statistics for health checks."""
    now = time.monotonic()
    live  = sum(1 for v in _STORE.values() if now < v["expires_at"])
    stale = len(_STORE) - live
    return {"total": len(_STORE), "live": live, "stale": stale}
