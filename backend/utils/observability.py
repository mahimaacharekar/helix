"""
utils/observability.py — Structured logging + request-scoped timing for Helix.

Design goals:
  1. Zero external dependencies beyond the stdlib.
  2. Switchable between human-readable text (dev) and newline-delimited JSON
     (production / log aggregators like Datadog, Loki, CloudWatch).
  3. A RequestTimer context manager that emits a structured timing record on exit.
  4. Helpers for logging every distinct operation type: retrieval, embedding,
     LLM calls, similarity scores, failures.

Usage:
    from utils.observability import get_logger, RequestTimer, log_failure

    logger = get_logger(__name__)

    with RequestTimer("retrieval.openalex", logger) as t:
        results = await search_openalex(query)
        t.set_meta(n_results=len(results))

    log_failure(logger, "ranker", exc, context={"query": query})

Log schema (JSON mode):
    {
        "ts":       "2026-02-19T18:00:00.123456",   # ISO-8601 UTC
        "level":    "INFO",
        "logger":   "retrieval.pipeline",
        "event":    "timer.end",                     # or "failure", "score", etc.
        "stage":    "retrieval.openalex",
        "elapsed_ms": 243.1,
        ...extra kwargs...
    }
"""
from __future__ import annotations

import json
import logging
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Generator

from config import LOG_LEVEL, LOG_FORMAT


# ─── JSON formatter ───────────────────────────────────────────────────────────

class _JsonFormatter(logging.Formatter):
    """Emit each log record as a single-line JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts":     datetime.now(timezone.utc).isoformat(),
            "level":  record.levelname,
            "logger": record.name,
            "msg":    record.getMessage(),
        }
        # Merge any extra fields attached via logger.info("...", extra={...})
        for key, val in record.__dict__.items():
            if key not in (
                "name", "msg", "args", "levelname", "levelno", "pathname",
                "filename", "module", "funcName", "created", "msecs",
                "relativeCreated", "thread", "threadName", "processName",
                "process", "message", "exc_info", "exc_text", "stack_info",
                "taskName",
            ):
                payload[key] = val
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


# ─── Logger factory ───────────────────────────────────────────────────────────

_configured = False

def _configure_root_logger() -> None:
    """Configure the root logger once at import time."""
    global _configured
    if _configured:
        return
    _configured = True

    root = logging.getLogger()
    root.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    # Remove any handlers added by uvicorn's lifespan before we configure
    for h in root.handlers[:]:
        root.removeHandler(h)

    handler = logging.StreamHandler(sys.stdout)
    if LOG_FORMAT == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
                datefmt="%H:%M:%S",
            )
        )
    root.addHandler(handler)


_configure_root_logger()


def get_logger(name: str) -> logging.Logger:
    """Return a named logger using the Helix logging configuration."""
    return logging.getLogger(name)


# ─── RequestTimer ─────────────────────────────────────────────────────────────

class RequestTimer:
    """
    Context manager that measures wall-clock time for a named pipeline stage
    and emits a structured log record on exit.

    Usage:
        with RequestTimer("embedding.encode", logger) as t:
            embs = encoder.encode(texts)
            t.set_meta(n_texts=len(texts), cache_hits=hits)
        # → logs: [embedding.encode] 47.3 ms  n_texts=12  cache_hits=9

    The exit log is emitted at INFO level on success, ERROR on exception.
    """

    def __init__(self, stage: str, logger: logging.Logger) -> None:
        self.stage = stage
        self._logger = logger
        self._start: float = 0.0
        self._meta: dict[str, Any] = {}

    def set_meta(self, **kwargs: Any) -> None:
        """Attach arbitrary key-value metadata to the exit log record."""
        self._meta.update(kwargs)

    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self._start) * 1000

    def __enter__(self) -> "RequestTimer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        elapsed = self.elapsed_ms()
        meta_str = "  ".join(f"{k}={v}" for k, v in self._meta.items())
        if exc_type is None:
            self._logger.info(
                f"[{self.stage}] {elapsed:.1f} ms  {meta_str}",
                extra={"stage": self.stage, "elapsed_ms": round(elapsed, 2), **self._meta},
            )
        else:
            self._logger.error(
                f"[{self.stage}] FAILED after {elapsed:.1f} ms — {exc_val}  {meta_str}",
                extra={
                    "stage": self.stage,
                    "elapsed_ms": round(elapsed, 2),
                    "error": str(exc_val),
                    **self._meta,
                },
                exc_info=True,
            )
        return False   # never suppress exceptions


# ─── Structured log helpers ───────────────────────────────────────────────────

def log_retrieval(
    logger: logging.Logger,
    stage: str,
    elapsed_ms: float,
    *,
    n_results: int = 0,
    query: str = "",
) -> None:
    """Log the outcome of a retrieval stage (OpenAlex, Semantic Scholar, etc.)."""
    logger.info(
        f"[{stage}] {elapsed_ms:.1f} ms  results={n_results}  query={query!r:.60}",
        extra={
            "event": "retrieval",
            "stage": stage,
            "elapsed_ms": round(elapsed_ms, 2),
            "n_results": n_results,
            "query": query[:120],
        },
    )


def log_embedding(
    logger: logging.Logger,
    elapsed_ms: float,
    *,
    n_texts: int,
    cache_hits: int,
    model: str = "",
) -> None:
    """Log the outcome of an embedding batch."""
    new_texts = n_texts - cache_hits
    logger.info(
        f"[embedding] {elapsed_ms:.1f} ms  n={n_texts}  hits={cache_hits}  new={new_texts}  model={model}",
        extra={
            "event": "embedding",
            "elapsed_ms": round(elapsed_ms, 2),
            "n_texts": n_texts,
            "cache_hits": cache_hits,
            "new_texts": new_texts,
            "model": model,
        },
    )


def log_llm(
    logger: logging.Logger,
    elapsed_ms: float,
    *,
    stage: str,
    model: str,
    prompt_chars: int,
    response_chars: int,
    eval_count: int = 0,
    prompt_eval_count: int = 0,
) -> None:
    """Log the outcome of an LLM generation call with token-usage data."""
    logger.info(
        f"[llm.{stage}] {elapsed_ms:.1f} ms  model={model}  "
        f"prompt_tokens={prompt_eval_count}  gen_tokens={eval_count}  "
        f"prompt_chars={prompt_chars}  response_chars={response_chars}",
        extra={
            "event": "llm",
            "stage": stage,
            "elapsed_ms": round(elapsed_ms, 2),
            "model": model,
            "prompt_eval_count": prompt_eval_count,
            "eval_count": eval_count,
            "prompt_chars": prompt_chars,
            "response_chars": response_chars,
        },
    )


def log_similarity_scores(
    logger: logging.Logger,
    scored_papers: list[dict],
) -> None:
    """
    Log semantic similarity scores for each ranked paper at INFO level.

    Args:
        scored_papers: List of dicts with keys: title, semantic_score,
                       recency_score, citation_score, final_score.
    """
    for rank, p in enumerate(scored_papers, 1):
        logger.info(
            f"[ranker] #{rank}  "
            f"sem={p.get('semantic_score', 0):.3f}  "
            f"rec={p.get('recency_score', 0):.3f}  "
            f"cit={p.get('citation_score', 0):.3f}  "
            f"final={p.get('final_score', 0):.3f}  "
            f"| {(p.get('title') or '')[:60]}",
            extra={
                "event": "score",
                "rank": rank,
                "semantic_score": p.get("semantic_score", 0),
                "recency_score": p.get("recency_score", 0),
                "citation_score": p.get("citation_score", 0),
                "final_score": p.get("final_score", 0),
                "title": (p.get("title") or "")[:120],
            },
        )


def log_failure(
    logger: logging.Logger,
    stage: str,
    exc: Exception,
    *,
    context: dict[str, Any] | None = None,
) -> None:
    """
    Log a non-fatal failure with full context so it can be traced in production.

    Args:
        stage:   The pipeline stage where the failure occurred.
        exc:     The caught exception.
        context: Optional dict of contextual metadata (query, top_k, etc.).
    """
    ctx = context or {}
    logger.error(
        f"[{stage}] FAILED — {type(exc).__name__}: {exc}",
        extra={
            "event": "failure",
            "stage": stage,
            "error_type": type(exc).__name__,
            "error_msg": str(exc),
            **ctx,
        },
        exc_info=True,
    )


def log_cache_hit(
    logger: logging.Logger,
    cache_key: str,
    ttl_remaining_s: float,
) -> None:
    """Log API response cache hits."""
    logger.info(
        f"[api.cache] HIT  key={cache_key[:40]}  ttl_remaining={ttl_remaining_s:.0f}s",
        extra={
            "event": "cache_hit",
            "cache_key": cache_key[:80],
            "ttl_remaining_s": round(ttl_remaining_s, 1),
        },
    )
