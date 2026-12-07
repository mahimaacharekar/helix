"""
retrieval/refiner.py — LLM-powered query decomposition, structured retrieval, and relevance filtering.

Responsibilities:
  1. decompose_query — transforms a research question into a structured blueprint (JSON).
  2. guardrail_filter — deterministic filter based on domain and outcome anchor terms.
  3. filter_relevant_papers — LLM-powered semantic scoring (final safety net).

This module implements the "Query Decomposition and Retrieval Control Engine" pattern.
"""
from __future__ import annotations

import json
import re
from typing import TypedDict, Optional

from llm.client import LLMClient
from utils.observability import get_logger

logger = get_logger(__name__)

# ─── Types ───────────────────────────────────────────────────────────────────

class QueryBlueprint(TypedDict):
    core_domain: str
    primary_outcome: str
    target_population: Optional[str]
    domain_anchor_terms: list[str]
    outcome_anchor_terms: list[str]
    structured_query: str
    guardrail_rule: str

# ─── Prompt Templates ─────────────────────────────────────────────────────────

_DECOMPOSE_SYSTEM = """
You are the Query Decomposition and Retrieval Control Engine
for a research intelligence system.

Your job is to transform a natural language research question
into a structured, domain-anchored retrieval blueprint
that maximizes precision and prevents thematic drift.

Follow the steps below strictly.

────────────────────────
STEP 1 — Identify Core Analytical Domain
────────────────────────
Extract the primary system, field, or environment being analyzed.
This must refer to the actual system under study
(e.g., remote learning, neural networks, supply chains).
Do NOT select broad social themes unless they are the primary system.
Return a single concise phrase.

────────────────────────
STEP 2 — Identify Primary Outcome Variable
────────────────────────
Extract what is being explained, measured, or evaluated.
Examples: achievement gap, mortality rate, robustness, efficiency.
Return a single concise phrase.

────────────────────────
STEP 3 — Identify Target Population or Context (if present)
────────────────────────
Extract demographic, geography, industry, or setting. Null if none.

────────────────────────
STEP 4 — Generate Core Domain Anchor Terms
────────────────────────
Produce 3–5 high-signal keywords or short phrases. 
Rules: System-specific, excludes generic terms.

────────────────────────
STEP 5 — Generate Outcome Anchor Terms
────────────────────────
Produce 3–5 high-signal keywords or short phrases.
Rules: Directly reflect measurable analytical outcomes.

────────────────────────
STEP 6 — Construct Structured Retrieval Query
────────────────────────
Construct a search string using the anchor terms.
CRITICAL: Use Boolean operators AND, OR in ALL CAPS.
Format: (Term1 OR Term2) AND (Term3 OR Term4)
Keep it focused. Do not exceed 8 total terms.

────────────────────────
STEP 7 — Deterministic Guardrail Rule
────────────────────────
Generate the enforcement rule:
A candidate paper may proceed to semantic ranking only if:
1. Its title OR abstract contains at least one Core Domain anchor term.
2. Its title OR abstract contains at least one Outcome anchor term.

────────────────────────
STEP 8 — Output Format
────────────────────────
Return ONLY the following JSON structure:
{
  "core_domain": "...",
  "primary_outcome": "...",
  "target_population": "... or null",
  "domain_anchor_terms": [...],
  "outcome_anchor_terms": [...],
  "structured_query": "...",
  "guardrail_rule": "..."
}
"""

_FILTER_SYSTEM = """
You are a strict research relevance grader.
Your job is to filter a list of academic papers based on the User's Query.

Rules:
1. Identify the intended DOMAIN of the User Query.
2. REJECT papers that are from a different, niche, or irrelevant domain.
3. Return ONLY a JSON object with a list of IDs: { "ids": [0, 2, 5] }.
4. No explanation.
"""

# ─── Public Functions ─────────────────────────────────────────────────────────

async def decompose_query(user_query: str) -> QueryBlueprint:
    """
    Decompose a natural language query into a structured retrieval blueprint.
    """
    llm = LLMClient()
    response = await llm.generate(
        system_prompt=_DECOMPOSE_SYSTEM,
        user_prompt=f'Research Question: "{user_query}"',
        json_mode=True,
    )

    try:
        blueprint = json.loads(response)
        # Ensure list consistency
        blueprint["domain_anchor_terms"] = [str(t).lower() for t in blueprint.get("domain_anchor_terms", [])]
        blueprint["outcome_anchor_terms"] = [str(t).lower() for t in blueprint.get("outcome_anchor_terms", [])]
        return blueprint
    except Exception as exc:
        logger.error(f"[refiner] Decomposition failed: {exc}. Falling back to basic blueprint.")
        return {
            "core_domain": "Unknown",
            "primary_outcome": "Unknown",
            "target_population": None,
            "domain_anchor_terms": user_query.split(),
            "outcome_anchor_terms": [],
            "structured_query": user_query,
            "guardrail_rule": "Fallback: No rule applied."
        }


def guardrail_filter(papers: list[dict], blueprint: QueryBlueprint) -> list[dict]:
    """
    Apply a deterministic filter based on the blueprint's anchor terms.
    A paper passes if its title or abstract matches the blueprint logic.
    """
    domain_anchors = [t.lower() for t in blueprint.get("domain_anchor_terms", [])]
    outcome_anchors = [t.lower() for t in blueprint.get("outcome_anchor_terms", [])]

    if not domain_anchors and not outcome_anchors:
        return papers

    # 1. Try Strict Filter: BOTH domain AND outcome terms must be present
    strict_filtered = []
    for paper in papers:
        text = f"{paper.get('title', '')} {paper.get('abstract', '')}".lower()
        has_domain = any(term in text for term in domain_anchors) if domain_anchors else True
        has_outcome = any(term in text for term in outcome_anchors) if outcome_anchors else True
        
        if has_domain and has_outcome:
            strict_filtered.append(paper)
    
    if strict_filtered:
        logger.info(f"[refiner] Strict guardrail passed {len(strict_filtered)} papers.")
        return strict_filtered

    # 2. Fallback: EITHER domain OR outcome terms (still semantically relevant)
    loose_filtered = []
    for paper in papers:
        text = f"{paper.get('title', '')} {paper.get('abstract', '')}".lower()
        has_domain = any(term in text for term in domain_anchors)
        has_outcome = any(term in text for term in outcome_anchors)
        if has_domain or has_outcome:
            loose_filtered.append(paper)
            
    if loose_filtered:
        logger.warning(f"[refiner] Strict filter returned zero. Falling back to loose filter ({len(loose_filtered)} papers).")
        return loose_filtered

    # 3. Last Resort: No anchors matched — return all to prevent "empty sidebar"
    logger.error("[refiner] Zero papers matched any anchor terms. Returning all candidates to avoid empty UI.")
    return papers


async def filter_relevant_papers(original_query: str, papers: list[dict]) -> list[dict]:
    """
    Final LLM-based safety net for paper relevance.
    """
    if not papers:
        return []

    papers_text = "\n".join(
        f"ID {i}: {p['title'][:100]}" for i, p in enumerate(papers)
    )

    llm = LLMClient()
    response = await llm.generate(
        system_prompt=_FILTER_SYSTEM,
        user_prompt=f'User Query: "{original_query}"\nPapers:\n{papers_text}',
        json_mode=True,
    )

    try:
        parsed = json.loads(response)
        # Handle both { "ids": [0,1] } and [0,1]
        ids_raw = parsed.get("ids") if isinstance(parsed, dict) else parsed
        
        if not isinstance(ids_raw, list):
            ids_raw = [ids_raw] if ids_raw is not None else []
            
        relevant_ids = []
        for i in ids_raw:
            try:
                idx = int(i)
                if 0 <= idx < len(papers):
                    relevant_ids.append(idx)
            except (ValueError, TypeError):
                continue
                
        return [papers[i] for i in relevant_ids]
    except Exception as exc:
        logger.warning(f"[refiner] Relevance filter failed: {exc}. Returning first 5.")
        return papers[:5]
