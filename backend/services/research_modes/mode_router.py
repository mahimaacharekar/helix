from services.research_modes.executive import generate_executive
from services.research_modes.argument_map import generate_argument_map
from services.research_modes.research_tree import generate_research_tree

def apply_mode(mode: str, research_text: str):
    if mode == "executive":
        return generate_executive(research_text)
    elif mode == "argument_map":
        return generate_argument_map(research_text)
    elif mode == "research_tree":
        return generate_research_tree(research_text)
    else:
        raise ValueError(f"Invalid mode: {mode}")
