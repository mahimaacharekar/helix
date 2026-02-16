from services.llm_service import LLMService

def generate_argument_map(research_text: str) -> str:
    llm = LLMService()
    
    system_prompt = """
    You are a debate logic expert.
    Your task is to map out the arguments found in the research abstracts.
    Format your response in Markdown with these EXACT headings:
    # Argument Map
    ## Central Claim
    ## Supporting Arguments
    ## Counterarguments
    ## Rebuttals
    ## Open Questions
    
    Focus on evidence-based claims and logical flow.
    """
    
    user_prompt = f"""
    Research Context:
    {research_text}
    
    Generate the Argument Map.
    """
    
    return llm.generate(system_prompt, user_prompt)
