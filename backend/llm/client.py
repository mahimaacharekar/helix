"""
llm/client.py — Ollama LLM client implementing LLMProvider.

Responsibilities:
  - HTTP transport to the Ollama /api/generate endpoint
  - Timing every call and logging via utils.observability
  - Extracting token usage from Ollama's response metadata
  - Implementing the LLMProvider protocol so callers are backend-agnostic

Token usage fields extracted from Ollama responses:
  eval_count         — tokens generated (output)
  prompt_eval_count  — tokens in the prompt (input)

These are logged but NOT surfaced to callers — the public API stays identical.

To swap to OpenAI later:
  1. Create llm/openai_client.py implementing LLMProvider
  2. Change the default in get_llm_client() below
  3. Zero changes to modes/ or retrieval/
"""
from __future__ import annotations

import json
import time
import requests

from config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TEMPERATURE,
    OLLAMA_TIMEOUT,
)
from utils.observability import get_logger, log_llm, log_failure

logger = get_logger(__name__)


class LLMClient:
    """
    Thin wrapper around the Ollama /api/generate endpoint.

    Implements the LLMProvider protocol — any code that type-checks against
    LLMProvider will accept this class without modification.
    """

    def __init__(
        self,
        model: str = OLLAMA_MODEL,
        base_url: str = OLLAMA_BASE_URL,
        temperature: float = OLLAMA_TEMPERATURE,
        timeout: int = OLLAMA_TIMEOUT,
    ) -> None:
        self.model = model
        self.base_url = base_url
        self.temperature = temperature
        self.timeout = timeout

    # ──────────────────────────────────────────────────────────────────────────
    # Public API (LLMProvider protocol)
    # ──────────────────────────────────────────────────────────────────────────

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = False,
        _stage: str = "generate",
        num_predict: int = 512,
    ) -> str:
        """
        Call Ollama with a system + user prompt pair asynchronously.
        """
        import httpx
        
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        payload: dict = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,
            "temperature": self.temperature,
            "options": {
                "num_predict": num_predict,
            },
        }
        if json_mode:
            payload["format"] = "json"

        t0 = time.perf_counter()
        try:
            # Use explicit per-phase timeouts: short connect, long read.
            # LLM generation (especially with large argument_map prompts) can take
            # several minutes on small models — the read timeout must accommodate that.
            _timeout = httpx.Timeout(connect=10.0, read=float(self.timeout), write=30.0, pool=10.0)
            async with httpx.AsyncClient(timeout=_timeout) as client:
                response = await client.post(self.base_url, json=payload)
                response.raise_for_status()
                data = response.json()

            elapsed_ms = (time.perf_counter() - t0) * 1000
            text = data.get("response", "")

            # ── Structured telemetry ─────────────────────────────────────────
            log_llm(
                logger,
                elapsed_ms,
                stage=_stage,
                model=self.model,
                prompt_chars=len(full_prompt),
                response_chars=len(text),
                eval_count=data.get("eval_count", 0),
                prompt_eval_count=data.get("prompt_eval_count", 0),
            )

            return text

        except httpx.HTTPError as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000
            log_failure(
                logger, f"llm.{_stage}", exc,
                context={"model": self.model, "elapsed_ms": round(elapsed_ms, 2), "url": self.base_url},
            )
            # Differentiate between connection issues and status errors
            if isinstance(exc, httpx.HTTPStatusError):
                raise RuntimeError(f"Ollama returned {exc.response.status_code}: {exc.response.text}") from exc
            raise RuntimeError(f"Ollama connection failed: {exc}") from exc
        except json.JSONDecodeError as exc:
            log_failure(logger, f"llm.{_stage}", exc, context={"model": self.model})
            raise RuntimeError(f"Invalid JSON response from Ollama at {self.base_url}") from exc


# ─── Future-proof factory function ────────────────────────────────────────────

def get_llm_client() -> LLMClient:
    """
    Factory that returns the configured LLM client.

    Centralising client construction here means future swaps only touch this
    function. Example future implementation:

        provider = os.getenv("LLM_PROVIDER", "ollama")
        if provider == "openai":
            from llm.openai_client import OpenAIClient
            return OpenAIClient()
        return LLMClient()
    """
    return LLMClient()
