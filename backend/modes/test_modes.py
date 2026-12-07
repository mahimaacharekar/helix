"""
test_modes.py — Structural validation of all three research modes.

Tests (no LLM required):
  1. Guard injection: all mode system prompts contain the guardrail text
  2. Section presence: all required headings exist in the system prompts
  3. Research Tree: JSON normaliser handles all edge cases
  4. Research Tree: Mermaid builder generates valid output
  5. Research Tree: 5 branches always present after normalisation
  6. Router: routes correctly, raises ValueError for unknown modes
  7. Mode functions: callable with dummy paper text (LLM is mocked)

Run:
    python test_modes.py
"""
import sys
import os

# Add parent directory to sys.path so we can import 'modes' and 'llm' when run directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from unittest.mock import patch, MagicMock

PASS = "  [PASS]"
FAIL = "  [FAIL]"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    mark = PASS if ok else FAIL
    print(f"{mark} {name}" + (f"  ({detail})" if detail else ""))


# ─── 1. Guard injection ───────────────────────────────────────────────────────
print("\n-- Guard Injection ----------------------------------------------------")
try:
    from modes._guards import GLOBAL_GUARDRAILS

    check("GLOBAL_GUARDRAILS is non-empty",   len(GLOBAL_GUARDRAILS) > 100)
    check("Grounding rule present",            "ONLY use information" in GLOBAL_GUARDRAILS)
    check("Invention ban present",             "Do NOT invent" in GLOBAL_GUARDRAILS)
    check("Uncertainty rule present",          "Insufficient evidence" in GLOBAL_GUARDRAILS)
    check("No follow-up rule present",         "do not ask" in GLOBAL_GUARDRAILS.lower())
    check("No filler rule present",            "Sure, I" in GLOBAL_GUARDRAILS or "introductory" in GLOBAL_GUARDRAILS)

    import modes.executive as _exec_mod
    import modes.argument_map as _arg_mod
    import modes.research_tree as _tree_mod

    for mod_name, mod in [("executive", _exec_mod), ("argument_map", _arg_mod), ("research_tree", _tree_mod)]:
        guards_injected = GLOBAL_GUARDRAILS[:50] in getattr(mod, "_SYSTEM", "")
        check(f"Guards injected into {mod_name}._SYSTEM", guards_injected)

except Exception as exc:
    check("Guard injection module", False, str(exc))


# ─── 2. Executive — section headings ──────────────────────────────────────────
print("\n-- Executive Brief Sections ------------------------------------------")
try:
    from modes.executive import _SYSTEM as EXEC_SYS

    required_sections = [
        "# Executive Brief",
        "## Central Insight",
        "## Key Findings",
        "## Trends Across Studies",
        "## Evidence Highlights",
        "## Risks & Limitations",
        "## Strategic Implications",
    ]
    for section in required_sections:
        check(f"Executive has '{section}'", section in EXEC_SYS)

    # Structural rules
    check("Executive requires 3-5 sentences in Central Insight", "3" in EXEC_SYS and "5" in EXEC_SYS)
    check("Executive requires 5-7 bullet points in Key Findings", "5–7" in EXEC_SYS or "5-7" in EXEC_SYS)
    check("Evidence Highlights references paper titles",           "Paper Title" in EXEC_SYS)
    check("Strategic Implications grounded in findings",          "grounded" in EXEC_SYS.lower() or "decision-maker" in EXEC_SYS)

except Exception as exc:
    check("Executive sections", False, str(exc))


# ─── 3. Argument Map — section headings ───────────────────────────────────────
print("\n-- Argument Map Sections ---------------------------------------------")
try:
    from modes.argument_map import _SYSTEM as ARG_SYS

    required_sections = [
        "# Argument Map",
        "## Central Claim",
        "## Supporting Arguments",
        "## Counterarguments",
        "## Rebuttals",
        "## Confidence Level",
    ]
    for section in required_sections:
        check(f"ArgMap has '{section}'", section in ARG_SYS)

    check("ArgMap has Strength field per argument",  "Strength" in ARG_SYS)
    check("ArgMap has Evidence field per argument",  "Evidence" in ARG_SYS)
    check("ArgMap has Source field per counter",     "Source" in ARG_SYS)
    check("ArgMap has HIGH/MODERATE/LOW scale",      "HIGH" in ARG_SYS and "MODERATE" in ARG_SYS and "LOW" in ARG_SYS)
    check("ArgMap handles missing counters",         "No direct counterarguments" in ARG_SYS)
    check("ArgMap handles unresolvable rebuttals",   "Unresolved" in ARG_SYS)

except Exception as exc:
    check("Argument map sections", False, str(exc))


# ─── 4. Research Tree — JSON normaliser ───────────────────────────────────────
print("\n-- Research Tree JSON Normaliser -------------------------------------")
try:
    from modes.research_tree import _normalise, _EXPECTED_BRANCHES, generate_research_tree

    # Test 1: perfect input passes through
    perfect = {
        "core_question": "What is quantum computing?",
        "branches": [
            {"id": i, "name": name, "items": [f"Item for {name}"]}
            for i, name in enumerate(_EXPECTED_BRANCHES, 1)
        ]
    }
    result = _normalise(perfect.copy(), "What is quantum computing?")
    check("Normaliser preserves 5 valid branches", len(result["branches"]) == 5)
    check("Normaliser preserves branch names",
          [b["name"] for b in result["branches"]] == _EXPECTED_BRANCHES)

    # Test 2: empty branches → 5 stubs
    result2 = _normalise({"core_question": "test"}, "test")
    check("Normaliser stubs all 5 missing branches", len(result2["branches"]) == 5)
    check("Stub items contain fallback text",
          "Insufficient evidence" in result2["branches"][0]["items"][0])

    # Test 3: partial branches → missing ones are stubbed
    partial = {
        "core_question": "partial",
        "branches": [
            {"id": 1, "name": "Theoretical Foundations", "items": ["Theory item"]},
            {"id": 3, "name": "Competing Perspectives", "items": ["Counter item"]},
        ]
    }
    result3 = _normalise(partial, "partial")
    check("Normaliser stubs 3 missing branches in partial input",
          len(result3["branches"]) == 5)
    branch_names = [b["name"] for b in result3["branches"]]
    check("Branch order is preserved after partial input",
          branch_names == _EXPECTED_BRANCHES)
    emp_branch = result3["branches"][1]   # Empirical Evidence — should be stub
    check("Missing branch has 'Insufficient evidence' stub",
          "Insufficient evidence" in emp_branch["items"][0])

    # Test 4: missing core_question → filled from query
    result4 = _normalise({}, "my query string")
    check("Missing core_question filled from query", result4["core_question"] == "my query string")

    # Test 5: non-list items field → replaced with stub
    bad_items = {
        "core_question": "test",
        "branches": [{"id": 1, "name": "Theoretical Foundations", "items": "not a list"}]
    }
    result5 = _normalise(bad_items, "test")
    check("Non-list items field is replaced with stub",
          isinstance(result5["branches"][0]["items"], list))

except Exception as exc:
    check("Research tree normaliser", False, str(exc))


# ─── 5. Research Tree — Mermaid builder ───────────────────────────────────────
print("\n-- Research Tree Mermaid Builder -------------------------------------")
try:
    from modes.research_tree import _build_mermaid, _sanitize

    test_data = {
        "core_question": "How does CRISPR work?",
        "branches": [
            {"id": 1, "name": "Theoretical Foundations", "items": ["DNA double-strand breaks", "Guide RNA specificity"]},
            {"id": 2, "name": "Empirical Evidence",      "items": ["Cas9 editing efficiency: 85% in vitro"]},
            {"id": 3, "name": "Competing Perspectives",  "items": ["Off-target concerns debated"]},
            {"id": 4, "name": "Research Gaps",           "items": ["Long-term safety unknown"]},
            {"id": 5, "name": "Future Directions",       "items": ["In vivo therapeutic delivery"]},
        ]
    }

    mermaid = _build_mermaid(test_data)
    check("Mermaid starts with 'mindmap'",             mermaid.startswith("mindmap"))
    check("Mermaid contains root node",                "root(" in mermaid)
    check("Mermaid contains 'Theoretical Foundations'","Theoretical Foundations" in mermaid)
    check("Mermaid contains 'Empirical Evidence'",     "Empirical Evidence" in mermaid)
    check("Mermaid contains 'Research Gaps'",          "Research Gaps" in mermaid)
    check("Mermaid contains 'Future Directions'",      "Future Directions" in mermaid)
    check("Mermaid contains leaf item",                "DNA double" in mermaid)

    # Sanitiser tests
    check("Sanitiser removes parentheses",    "(" not in _sanitize("test (item)"))
    check("Sanitiser removes brackets",       "[" not in _sanitize("test [ref]"))
    check("Sanitiser removes colons",         ":" not in _sanitize("ratio: 1:2"))
    check("Sanitiser truncates at 60 chars",  len(_sanitize("x" * 100)) <= 60)

except Exception as exc:
    check("Mermaid builder", False, str(exc))


# ─── 6. Router ────────────────────────────────────────────────────────────────
print("\n-- Mode Router -------------------------------------------------------")
try:
    from modes.router import apply_mode, _HANDLERS

    check("Router has 'executive' key",       "executive"     in _HANDLERS)
    check("Router has 'argument_map' key",    "argument_map"  in _HANDLERS)
    check("Router has 'research_tree' key",   "research_tree" in _HANDLERS)

    # Unknown mode must raise ValueError
    try:
        apply_mode("unknown_mode", "text", "query")
        check("Router raises ValueError for unknown mode", False, "No exception raised")
    except ValueError as ve:
        check("Router raises ValueError for unknown mode", True, str(ve)[:40])

except Exception as exc:
    check("Mode router", False, str(exc))


# ─── 7. Mode functions callable with mocked LLM ───────────────────────────────
print("\n-- Mode Functions (mocked LLM) ---------------------------------------")

DUMMY_PAPERS = """\
Title: Attention Is All You Need
Abstract: Transformers use self-attention to process sequences in parallel.

Title: BERT: Pre-training Deep Bidirectional Transformers
Abstract: BERT achieves state-of-the-art results on 11 NLP tasks using masked language modelling.
"""
DUMMY_QUERY = "How do transformers work?"

MOCK_EXECUTIVE_RESPONSE = """\
# Executive Brief
## Central Insight
Transformer models have fundamentally changed NLP by replacing recurrence with self-attention.
## Key Findings
- Studies show attention is more parallelisable than RNNs.
## Trends Across Studies
Both papers converge on attention-based architectures.
## Evidence Highlights
**Attention Is All You Need**: Demonstrated attention alone achieves top performance.
## Risks & Limitations
- Transfer learning benefits may be language-specific.
## Strategic Implications
- Adopt transformer architectures for NLP pipelines.
"""

MOCK_ARGUMENT_RESPONSE = """\
# Argument Map
## Central Claim
Self-attention is the key driver of modern NLP performance.
## Supporting Arguments
1. **Argument:** Parallel computation improves training speed.
   **Evidence:** 'Attention Is All You Need'
   **Strength:** Strong
## Counterarguments
No direct counterarguments identified in provided sources.
## Rebuttals
N/A
## Confidence Level
**Overall Confidence: MODERATE**
Justification: Two strong papers but limited scope.
"""

MOCK_TREE_JSON = json.dumps({
    "core_question": "How do transformers work?",
    "branches": [
        {"id": 1, "name": "Theoretical Foundations",  "items": ["Self-attention mechanism"]},
        {"id": 2, "name": "Empirical Evidence",        "items": ["BERT achieves SOTA on 11 tasks"]},
        {"id": 3, "name": "Competing Perspectives",    "items": ["No competing perspectives identified"]},
        {"id": 4, "name": "Research Gaps",             "items": ["Interpretability of attention weights"]},
        {"id": 5, "name": "Future Directions",         "items": ["Cross-modal attention"]},
    ]
})

try:
    with patch("modes.executive.LLMClient") as MockExec, \
         patch("modes.argument_map.LLMClient") as MockArg, \
         patch("modes.research_tree.LLMClient") as MockTree:
        
        mock_instance = MagicMock()
        MockExec.return_value = mock_instance
        MockArg.return_value = mock_instance
        MockTree.return_value = mock_instance

        # Executive
        mock_instance.generate.return_value = MOCK_EXECUTIVE_RESPONSE
        from modes.executive import generate_executive
        result_exec = generate_executive(DUMMY_PAPERS, DUMMY_QUERY)
        check("generate_executive returns string",          isinstance(result_exec, str))
        check("Executive output has '# Executive Brief'",  "# Executive Brief" in result_exec)
        check("Executive output has '## Central Insight'", "## Central Insight" in result_exec)
        check("Executive output has '## Key Findings'",    "## Key Findings" in result_exec)

        # Argument Map
        mock_instance.generate.return_value = MOCK_ARGUMENT_RESPONSE
        from modes.argument_map import generate_argument_map
        result_arg = generate_argument_map(DUMMY_PAPERS, DUMMY_QUERY)
        check("generate_argument_map returns string",             isinstance(result_arg, str))
        check("Argument output has '# Argument Map'",            "# Argument Map" in result_arg)
        check("Argument output has '## Confidence Level'",       "## Confidence Level" in result_arg)
        check("Argument output has HIGH/MODERATE/LOW",           any(w in result_arg for w in ["HIGH","MODERATE","LOW"]))

        # Research Tree
        mock_instance.generate.return_value = MOCK_TREE_JSON
        from modes.research_tree import generate_research_tree
        result_tree = generate_research_tree(DUMMY_PAPERS, DUMMY_QUERY)
        check("generate_research_tree returns dict",             isinstance(result_tree, dict))
        check("Research tree has 'json_structure' key",          "json_structure" in result_tree)
        check("Research tree has 'mermaid_chart' key",           "mermaid_chart" in result_tree)
        check("JSON structure has 5 branches",                   len(result_tree["json_structure"]["branches"]) == 5)
        check("Mermaid chart is non-empty string",               isinstance(result_tree["mermaid_chart"], str) and len(result_tree["mermaid_chart"]) > 10)
        check("Mermaid has 'Theoretical Foundations'",           "Theoretical Foundations" in result_tree["mermaid_chart"])
        check("Mermaid has 'Research Gaps'",                     "Research Gaps" in result_tree["mermaid_chart"])

        # Research Tree — broken JSON fallback
        mock_instance.generate.return_value = "This is not valid JSON at all!!!"
        result_broken = generate_research_tree(DUMMY_PAPERS, DUMMY_QUERY)
        check("Broken JSON: still returns dict",              isinstance(result_broken, dict))
        check("Broken JSON: 5 branches from normaliser",     len(result_broken["json_structure"]["branches"]) == 5)
        check("Broken JSON: mermaid still generated",        "mindmap" in result_broken["mermaid_chart"])

except Exception as exc:
    check("Mode callable tests", False, str(exc))
    import traceback; traceback.print_exc()


# ─── Summary ──────────────────────────────────────────────────────────────────
print("\n======================================================================")
passed = sum(1 for _, ok, _ in results if ok)
total  = len(results)
print(f"Results: {passed}/{total} passed")
if passed == total:
    print("All tests passed")
else:
    print("\nFailed tests:")
    for name, ok, detail in results:
        if not ok:
            print(f"  FAIL: {name}  {detail}")
    sys.exit(1)
