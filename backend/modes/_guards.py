"""
modes/_guards.py — Shared hallucination guardrails injected into every mode prompt.

These rules form the universal discipline layer applied to all synthesis modes.
They are inserted into the system prompt BEFORE the mode-specific instructions
so the model treats them as hard constraints, not suggestions.

Why a shared file:
  - Single place to tighten or relax global constraints.
  - Guarantees all modes inherit the same ground-truth discipline.
  - Prevents the "open-questions drift" where individual prompt rewrites
    accidentally drop a constraint.
"""

GLOBAL_GUARDRAILS = """
=== CORE RULES ===
1. GROUNDING: Use ONLY the Research Context provided. Never add outside info.
2. CITATIONS: Every claim must end with [Source: "Title"].
3. NO HALLUCINATION: If info is missing, write "Insufficient evidence in provided sources."
4. TONE: Professional, third-person. No conversational filler ("Sure", "I'll", etc).
5. STYLE: Simple, direct language. No jargon.
6. FORMAT: Use exact headings provided. No extra headings or meta-talk.
=== END RULES ===
"""
