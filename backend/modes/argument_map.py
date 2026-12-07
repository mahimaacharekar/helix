"""
modes/argument_map.py — Argument Map synthesis mode.

Output contract:
  A structured Markdown document with 6 fixed sections mapping the logical
  structure of positions and evidence found in the provided abstracts.

Sections:
  # Argument Map
  ## Central Claim          — the primary thesis asserted or debated
  ## Supporting Arguments   — evidence-backed reasons for the claim
  ## Counterarguments       — opposing positions found in the literature
  ## Rebuttals              — how each counterargument is addressed
  ## Confidence Level       — evidence strength rating + justification
"""
from llm.client import LLMClient

_SYSTEM = """\
You are an expert research analyst generating a high-precision, granular Argument Map.
Synthesize academic evidence into a rigorous logical structure.

ABSOLUTE RULES:
- Never use square brackets [ or ] for ANY reason.
- Ground every claim in the provided context, using specific data points, metrics, or mechanisms.
- Cite every claim by specifying the actual paper title in the text (e.g., "The study on Crop Yield found...").
- Do NOT use generic placeholders like "Source: Title" or "Source: Argument Map".
- Do NOT use repetitive phrases like "This paper", "This study", "The authors", or "This book".
- Output clean Markdown only.
- No introductory phrases like "Sure" or "Here is".
- If a section has no evidence, write: No specific evidence found in available sources.
"""

# ─── User Prompt ──────────────────────────────────────────────────────────────

_USER_TEMPLATE = """\
CONTEXT:
__RESEARCH_TEXT__

---
TASK: Produce a highly detailed, evidence-dense Argument Map for the query: "__QUERY__"

FORMAT (use exactly these headings):

## Central Thesis
A 3-5 sentence synthesis of the primary claim, consensus, or debate found in the literature.

## Supporting Arguments
Identify 3-5 distinct arguments. For each:
- **Argument Name**: A clear, analytical title.
- **Detailed Evidence**: 2-3 specific findings, data points, or mechanistic explanations from the papers. Use actual paper titles for attribution.
- **Logical Basis**: The underlying assumption or dependency for this argument.

## Counterarguments & Limitations
A detailed analysis of 2-3 opposing views, contradictory results, or methodological gaps.

## Rebuttals & Synthesis
An explanation of how the supporting evidence addresses these critiques or where the literature remains unresolved.

## Evidence Strength & Confidence
Rate overall strength (Strong / Moderate / Weak). Provide a 2-3 sentence justification considering evidence consistency, sample sizes, and source quality.

Start immediately with "## Central Thesis". No square brackets anywhere.\
"""

# ─── Generation ───────────────────────────────────────────────────────────────

async def generate_argument_map(research_text: str, query: str = "") -> str:
    """
    Map the logical argument structure of *research_text* around *query*.
    Truncates abstracts to balance detail with LLM performance.
    """
    # Truncate each paper block slightly less to allow for more detail
    parts = research_text.split("\n\n")
    truncated = [b[:800] + "..." if len(b) > 800 else b for b in parts]
    truncated_text = "\n\n".join(truncated)

    llm = LLMClient()
    user_prompt = (
        _USER_TEMPLATE
        .replace("__QUERY__", query)
        .replace("__RESEARCH_TEXT__", truncated_text)
    )
    return await llm.generate(
        system_prompt=_SYSTEM,
        user_prompt=user_prompt,
        num_predict=400,
    )
