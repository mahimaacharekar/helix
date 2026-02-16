from services.llm_service import LLMService

def generate_executive(research_text: str) -> str:
    llm = LLMService()
    
    system_prompt = """
    You are an executive research analyst.
    Your task is to synthesize research abstracts into a concise Executive Brief.
    Format your response in Markdown with these EXACT headings:
    # Executive Brief
    ## Core Question
    ## Key Findings
    ## Risks & Uncertainties
    ## Confidence Level
    ## Bottom Line
    
    Keep it professional, direct, and actionable.
    """
    
    user_prompt = f"""
    Research Context:
    {research_text}
    
    Generate the Executive Brief.
    """
    
    return llm.generate(system_prompt, user_prompt)
