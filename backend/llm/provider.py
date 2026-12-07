"""
llm/provider.py — Abstract base for LLM provider backends.

WHY THIS EXISTS
───────────────
The current backend is Ollama. Future providers might include:
  - OpenAI / Azure OpenAI (GPT-4o, o3)
  - Anthropic Claude
  - Google Gemini
  - HuggingFace Inference Endpoints
  - vLLM, LM Studio, or any OpenAI-compatible endpoint

By coding to this Protocol, upstream callers (modes/, retrieval/refiner.py)
never need to change — you swap the concrete implementation in llm/client.py
(or add a factory) and everything still works.

SWAPPING GUIDE
──────────────
1. Create a new class implementing LLMProvider — e.g. OpenAIClient.
2. Match the generate() signature exactly.
3. In llm/client.py, change `_DEFAULT_CLIENT` or inject via DI.
4. Zero changes needed in modes/ or retrieval/.

FUTURE EXTENSIONS
─────────────────
- generate_stream() → AsyncGenerator[str, None]  (streaming responses)
- embed(texts) → np.ndarray                       (model as embedding backend)
- count_tokens(text) → int                        (precise token budgeting)
"""
from __future__ import annotations
from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMProvider(Protocol):
    """
    Structural protocol for all LLM provider backends.

    Any class implementing generate() with this exact signature automatically
    satisfies this protocol — no explicit inheritance required.
    """

    model: str   # Identifier for the model being used (for logging)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = False,
    ) -> str:
        """
        Generate a completion from *system_prompt* + *user_prompt*.

        Args:
            system_prompt: Role/instruction context for the model.
            user_prompt:   The primary input text.
            json_mode:     If True, instruct the model to emit valid JSON.

        Returns:
            The model's response as a raw string.

        Raises:
            RuntimeError: On any transport or model error.
        """
        ...
