"""
modes/research_tree.py — Research Tree (hierarchical reasoning map) synthesis mode.

Output contract:
  Returns a dict with two representations:
    - json_structure: Structured JSON with 5 fixed branches + items per branch
    - mermaid_chart:  Mermaid mindmap string built deterministically from the JSON

Fixed branch schema (5 branches):
  Branch 1: Theoretical Foundations  — conceptual frameworks, definitions, models
  Branch 2: Empirical Evidence        — key experiments, findings, datasets cited
  Branch 3: Competing Perspectives    — divergent views, contradictions
  Branch 4: Research Gaps             — what the literature leaves unanswered
  Branch 5: Future Directions         — where the field is heading / what's next

JSON Schema:
{
  "core_question": "...",
  "branches": [
    {
      "id": 1,
      "name": "Theoretical Foundations",
      "items": ["...", "..."]
    },
    ...up to 5 branches...
  ]
}

Mermaid schema: mindmap with root = core_question, first-level = branch names,
second-level = items under each branch.
"""
import json
import re
import logging
from llm.client import LLMClient
from modes._guards import GLOBAL_GUARDRAILS

logger = logging.getLogger(__name__)

# ─── Mermaid sanitisation ─────────────────────────────────────────────────────
# Characters that break Mermaid mindmap node labels
_MERMAID_UNSAFE = re.compile(r'[()[\]"\'{}|<>:#+\-*]')
_WHITESPACE = re.compile(r'\s+')


def _sanitize(text: str, max_len: int = 60) -> str:
    """
    Make *text* safe for use as a Mermaid mindmap node label.

    - Removes characters that break Mermaid parser
    - Collapses whitespace
    - Truncates to *max_len* characters to prevent line wrapping
    """
    text = _MERMAID_UNSAFE.sub(" ", text)
    text = _WHITESPACE.sub(" ", text).strip()
    return text[:max_len]


# ─── System Prompt ────────────────────────────────────────────────────────────

_JSON_SCHEMA_EXAMPLE = """{
  "core_question": "What is the role of attention mechanisms in modern NLP?",
  "branches": [
    {
      "id": 1,
      "name": "Theoretical Foundations",
      "items": [
        "Self-attention computes pairwise token relevance scores",
        "Transformer architecture replaces recurrence with parallelisable attention"
      ]
    },
    {
      "id": 2,
      "name": "Empirical Evidence",
      "items": [
        "BERT outperforms RNN baselines on 11 NLP benchmarks",
        "Attention maps correlate with syntactic structure in dependency parsing"
      ]
    },
    {
      "id": 3,
      "name": "Competing Perspectives",
      "items": [
        "Some argue attention does not implement true linguistic structure",
        "Quadratic complexity limits scalability for long documents"
      ]
    },
    {
      "id": 4,
      "name": "Research Gaps",
      "items": [
        "Interpretability of attention weights remains disputed",
        "Few studies examine attention in low-resource language settings"
      ]
    },
    {
      "id": 5,
      "name": "Future Directions",
      "items": [
        "Linear attention approximations for long-context modelling",
        "Cross-modal attention for vision-language tasks"
      ]
    }
  ]
}"""

_SYSTEM = """\
You are a research assistant. Synthesize the provided abstracts into the requested JSON format.

STYLE RULES:
- Do NOT use phrases like "This paper", "This study", "The authors", or "This book".
- Instead, speak analytically and synthesized (e.g., "Deep learning models in NLP specifically use...").
- Act as though you are writing a direct encyclopedic entry on the topic based on provided evidence.
"""

# ─── User Prompt ──────────────────────────────────────────────────────────────

_USER_TEMPLATE = """\
CONTEXT:
__RESEARCH_TEXT__

---
QUERY: "__QUERY__"

Write a concise JSON response that summarizes the context papers. 
For each of the 5 branches listed below, write a single concise sentence that synthesizes the papers' findings about that topic.

FORMAT REQUIREMENT:
Output ONLY valid JSON matching this exact structure. Replace the "FILL_IN_YOUR_SENTENCE" placeholders with your short sentences. 

{
  "core_question": "__QUERY__",
  "branches": [
    {
      "name": "Theoretical Foundations",
      "items": ["FILL_IN_YOUR_SENTENCE"]
    },
    {
      "name": "Empirical Evidence",
      "items": ["FILL_IN_YOUR_SENTENCE"]
    },
    {
      "name": "Competing Perspectives",
      "items": ["FILL_IN_YOUR_SENTENCE"]
    },
    {
      "name": "Research Gaps",
      "items": ["FILL_IN_YOUR_SENTENCE"]
    },
    {
      "name": "Future Directions",
      "items": ["FILL_IN_YOUR_SENTENCE"]
    }
  ]
}

Return ONLY valid JSON. You MUST include all 5 branches in your response.\
"""

# ─── Mermaid Builder ──────────────────────────────────────────────────────────

_BRANCH_ICONS = {
    1: "T",   # Theoretical
    2: "E",   # Empirical
    3: "C",   # Competing
    4: "G",   # Gaps
    5: "F",   # Future
}


def _build_mermaid(data: dict) -> str:
    """
    Convert a validated research tree JSON dict into Mermaid mindmap syntax.

    Uses the 5-branch fixed schema. Branches are rendered as first-level nodes;
    items are second-level leaf nodes.
    """
    core = _sanitize(data.get("core_question", "Research Question"), max_len=70)
    lines = ["mindmap", f'  root(("{core}"))']

    for branch in data.get("branches", []):
        branch_id = branch.get("id", 0)
        name = _sanitize(branch.get("name", f"Branch {branch_id}"))
        lines.append(f"    {name}")

        for item in branch.get("items", []):
            safe_item = _sanitize(str(item))
            lines.append(f"      {safe_item}")

    return "\n".join(lines)


# ─── JSON Validation + Normalisation ─────────────────────────────────────────

_EXPECTED_BRANCHES = [
    "Theoretical Foundations",
    "Empirical Evidence",
    "Competing Perspectives",
    "Research Gaps",
    "Future Directions",
]


def _cap(text: str) -> str:
    """Capitalize first letter of a string, leaving the rest as-is."""
    text = text.strip()
    return text[0].upper() + text[1:] if text else text


def _normalise(data: dict, query: str) -> dict:
    """
    Validate and repair the LLM's JSON output to match the 5-branch schema.
    Handles two formats:
      1. Flat keys b1-b5 (new simplified prompt format)
      2. Classic 'branches' array with 'name' / 'items' keys (legacy)
    """
    if not isinstance(data, dict):
        data = {}

    # Ensure core_question
    core_q = data.get("core_question") or query or "Research Question"

    # ── Format 1: flat b1-b5 keys ──────────────────────────────────────────────
    flat_keys = [f"b{i}" for i in range(1, 6)]
    has_flat = any(k in data for k in flat_keys)

    if has_flat:
        normalised_branches = []
        for i, name in enumerate(_EXPECTED_BRANCHES, start=1):
            key = f"b{i}"
            raw_items = data.get(key, [])
            # Accept list or coerce string to single-item list
            if isinstance(raw_items, str):
                raw_items = [raw_items] if raw_items.strip() else []
            items = [_cap(str(it)) for it in raw_items if str(it).strip()] if raw_items else []
            if not items:
                items = ["Insufficient evidence in provided sources."]
            normalised_branches.append({"id": i, "name": name, "items": items})
        return {"core_question": _cap(core_q), "branches": normalised_branches}

    # ── Format 2: classic branches array (name-match) ─────────────────────────
    existing: dict[str, dict] = {}
    for b in data.get("branches", []):
        name = b.get("name", "")
        existing[name] = b

    normalised_branches = []
    for i, name in enumerate(_EXPECTED_BRANCHES, start=1):
        if name in existing:
            branch = existing[name]
            branch["id"] = i
            branch["name"] = name
            raw_items = branch.get("items", [])
            if isinstance(raw_items, str):
                raw_items = [raw_items] if raw_items.strip() else []
            elif not isinstance(raw_items, list):
                raw_items = []
                
            items = [_cap(str(it)) for it in raw_items if str(it).strip()]
            if not items:
                items = ["Insufficient evidence in provided sources."]
            branch["items"] = items
        else:
            branch = {
                "id": i,
                "name": name,
                "items": ["Insufficient evidence in provided sources."],
            }
        normalised_branches.append(branch)

    return {"core_question": _cap(core_q), "branches": normalised_branches}



# ─── Generation ───────────────────────────────────────────────────────────────

async def generate_research_tree(research_text: str, query: str = "") -> dict:
    """
    Generate a 5-branch research tree from *research_text*.
    Truncates abstracts to keep input tokens low for faster LLM response.
    """
    # Truncate each paper block to reduce LLM input size
    parts = research_text.split("\n\n")
    truncated = [b[:800] + "..." if len(b) > 800 else b for b in parts]
    truncated_text = "\n\n".join(truncated)

    llm = LLMClient()
    user_prompt = (
        _USER_TEMPLATE
        .replace("__QUERY__", query)
        .replace("__RESEARCH_TEXT__", truncated_text)
    )
    response_text = await llm.generate(
        system_prompt=_SYSTEM,
        user_prompt=user_prompt,
        json_mode=True,
        num_predict=400,
    )

    response_text = response_text.strip()
    # Aggressively strip Markdown codeblock syntax
    if response_text.startswith("```json"):
        response_text = response_text[7:]
    elif response_text.startswith("```"):
        response_text = response_text[3:]
    if response_text.endswith("```"):
        response_text = response_text[:-3]
    response_text = response_text.strip()

    # Parse JSON
    try:
        raw_data = json.loads(response_text)
    except json.JSONDecodeError:
        # Try extracting JSON from within the response
        import re
        m = re.search(r'\{.*\}', response_text, re.DOTALL)
        if m:
            clean_json = m.group()
            try:
                raw_data = json.loads(clean_json)
            except Exception:
                # One last attempt: maybe it's just missing a closing bracket if it was cut off
                try:
                    raw_data = json.loads(clean_json + "}")
                except Exception:
                    raw_data = {}
        else:
            logger.warning("[ResearchTree] JSON parse failed, using stub structure.")
            raw_data = {}

    # Normalise: map b1-b5 flat keys OR classic branches array
    data = _normalise(raw_data, query)

    return {
        "json_structure": data,
        "mermaid_chart": _build_mermaid(data),
    }
