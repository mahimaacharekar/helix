from services.llm_service import LLMService
import json

def generate_research_tree(research_text: str) -> dict:
    llm = LLMService()
    
    system_prompt = """
    You are a research taxonomist.
    Analyze the provided research text and structure it into a JSON hierarchy.
    Usage STRICT JSON format.
    
    Required Schema:
    {
        "topic": "Main Topic",
        "domains": [
            {
                "name": "Subtopic/Domain Name",
                "items": ["Finding 1", "Finding 2"]
            }
        ]
    }
    """
    
    user_prompt = f"""
    Research Context:
    {research_text}
    
    Generate the JSON structure.
    """
    
    # Enable JSON mode for reliability
    response_text = llm.generate(system_prompt, user_prompt, json_mode=True)
    
    try:
        data = json.loads(response_text)
    except json.JSONDecodeError:
        # Fallback if LLM fails strict JSON
        data = {
            "topic": "Error Parsing LLM Output",
            "domains": [
                {
                    "name": "Raw Output",
                    "items": [response_text[:100] + "..."]
                }
            ]
        }

    # Generate Mermaid Mindmap Syntax
    # Docs: https://mermaid.js.org/syntax/mindmap.html
    mermaid = "mindmap\n"
    topic = data.get('topic', 'Research')
    # Sanitize topic
    safe_topic = topic.replace("(", "").replace(")", "").replace("[", "").replace("]", "")
    mermaid += f"  root(({safe_topic}))\n"
    
    for domain in data.get('domains', []):
        name = domain.get('name', 'Unknown')
        safe_name = name.replace("(", "").replace(")", "").replace("[", "").replace("]", "")
        mermaid += f"    {safe_name}\n"
        
        for item in domain.get('items', []):
            # Sanitize item text for mermaid (simple replace)
            safe_item = item.replace("(", "").replace(")", "").replace("[", "").replace("]", "")
            mermaid += f"      {safe_item}\n"

    return {
        "json_structure": data,
        "mermaid_chart": mermaid
    }
