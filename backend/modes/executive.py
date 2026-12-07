"""
modes/executive.py — Executive Brief synthesis mode.

Output contract:
  A structured Markdown document with 7 fixed sections. Every section must
  be grounded in the provided paper abstracts. The LLM may not invent data.

Sections:
  # Executive Brief
  ## Central Insight        — 3-5 sentence thesis
  ## Key Findings           — 5-7 evidence-grounded bullet points
  ## Trends Across Studies  — patterns and convergences across papers
  ## Evidence Highlights    — the 2-3 strongest specific findings
  ## Risks & Limitations    — gaps, contradictions, methodological concerns
  ## Strategic Implications — what a decision-maker should take away
"""
from llm.client import LLMClient
from modes._guards import GLOBAL_GUARDRAILS

_SYSTEM = """\
You are a research assistant. Synthesize the provided abstracts into the requested format.

STYLE RULES:
- Do NOT use phrases like "This paper", "This study", "The author", or "This book".
- ALWAYS refer to sources collectively using phrases like "The papers", "These studies", or "The corpus".
- Speak with analytical authority as if synthesizing deep scientific consensus.
"""

# ─── User Prompt ──────────────────────────────────────────────────────────────

_USER_TEMPLATE = """\
CONTEXT:
__RESEARCH_TEXT__

---
TASK: Write a comprehensive Executive Brief for: "__QUERY__"

RULES: Use ONLY the context above. Cite with [Source: "Title"]. No outside info.

FORMAT (use these exact headings):
# Executive Brief

## Executive Summary
2-3 paragraphs synthesizing the core answer to the query. Cover the main consensus, key debates, and overall state of the field.

## Key Scientific Findings
- Finding 1 [Source: "Title"]
- Finding 2 [Source: "Title"]
- Finding 3 [Source: "Title"]
- Finding 4 [Source: "Title"]
- Finding 5 [Source: "Title"]
- Finding 6 [Source: "Title"]
- (Include 6-8 detailed, evidence-grounded findings across the papers)

## Trends Across Studies
Identify 3-4 recurring patterns, convergences, or emerging themes that appear across multiple papers. Write in paragraph form.

## Evidence Highlights
The 2-3 strongest or most surprising specific findings from the corpus, with brief explanation of why they matter.

## Risks & Limitations
- Gap or limitation 1
- Gap or limitation 2
- Gap or limitation 3
Identify methodological concerns, contradictions, or open questions in the research.

## Strategic Implications
3-4 actionable takeaways for a decision-maker or researcher based on the synthesized evidence.

Start with "# Executive Brief". Be thorough and analytical.\
"""

# ─── Generation ───────────────────────────────────────────────────────────────

async def generate_executive(research_text: str, query: str = "") -> str:
    """
    Synthesise *research_text* into a detailed Executive Brief.
    Provides generous context and token budget for comprehensive output.
    """
    # Truncate each paper's abstract to preserve context while managing tokens
    lines = research_text.split("\n\n")
    truncated_parts = []
    for block in lines:
        if len(block) > 1800:
            block = block[:1800] + "..."
        truncated_parts.append(block)
    truncated_text = "\n\n".join(truncated_parts)

    llm = LLMClient()
    user_prompt = (
        _USER_TEMPLATE
        .replace("__QUERY__", query)
        .replace("__RESEARCH_TEXT__", truncated_text)
    )
    return await llm.generate(
        system_prompt=_SYSTEM,
        user_prompt=user_prompt,
        num_predict=1200,
    )
