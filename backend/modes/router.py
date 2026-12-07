"""
modes/router.py — Dispatch research text to the correct output mode.
"""
from modes.executive import generate_executive
from modes.argument_map import generate_argument_map
from modes.research_tree import generate_research_tree

_HANDLERS = {
    "executive": generate_executive,
    "argument_map": generate_argument_map,
    "research_tree": generate_research_tree,
}


async def apply_mode(mode: str, research_text: str, query: str = "") -> str | dict:
    """
    Route *research_text* through the requested synthesis mode asynchronously.
    """
    handler = _HANDLERS.get(mode)
    if handler is None:
        raise ValueError(f"Unknown mode '{mode}'. Valid modes: {list(_HANDLERS)}")
    return await handler(research_text, query)
