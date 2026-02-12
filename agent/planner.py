import json
from llm.client import LLMClient
from models.schemas import ResearchPlan


class Planner:
    def __init__(self):
        self.llm = LLMClient()

    def create_plan(self, user_query: str) -> ResearchPlan:
        system_prompt = """
        You are a research planning assistant.
        Always respond ONLY with valid JSON.
        Do not include explanations.
        Do not wrap the JSON in markdown code blocks.
        """

        user_prompt = f"""
        Break the following research question into 5 clear subtopics.

        Question: {user_query}

        Return JSON in this exact format:
        {{
            "main_topic": "...",
            "subtopics": ["...", "...", "...", "...", "..."]
        }}
        """

        response = self.llm.generate(system_prompt, user_prompt)

        # Clean markdown formatting if present
        cleaned = response.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.replace("```json", "")
            cleaned = cleaned.replace("```", "")
            cleaned = cleaned.strip()
 

        # Convert string → dictionary
        parsed = json.loads(cleaned)

        # Validate structure using Pydantic
        return ResearchPlan(**parsed)
