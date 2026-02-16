from llm.client import LLMClient
from agent.state import AgentState
from tools.openalex_search import OpenAlexSearchTool
from tools.semanticscholar_search import SemanticScholarSearchTool


class Executor:
    def __init__(self):
        self.llm = LLMClient()
        self.openalex = OpenAlexSearchTool()
        self.semanticscholar = SemanticScholarSearchTool()

    def execute(self, state: AgentState):
        for subtopic in state.plan.subtopics:
            print(f"\nProcessing subtopic: {subtopic}")

            # 1️⃣ Fetch real research papers
            search_query = f"{state.original_query} {subtopic}"
            
            # Use both tools
            papers_alex = self.openalex.search(search_query, max_results=2)
            papers_semantic = self.semanticscholar.search(search_query, max_results=2)
            
            papers = papers_alex + papers_semantic

            combined_context = ""
            for paper in papers:
                combined_context += (
                    f"\nTitle: {paper.get('title', 'Unknown')}\n"
                    f"Source: {paper.get('source', 'Unknown')}\n"
                    f"Abstract: {paper.get('summary', 'No abstract')}\n"
                )

            # 2️⃣ Send grounded context to Gemini
            system_prompt = """
            You are a research assistant.
            Use ONLY the provided research abstracts.
            Do not invent information outside the abstracts.
            """

            user_prompt = f"""
            Original Research Question:
            {state.original_query}

            Subtopic:
            {subtopic}

            Research Abstracts:
            {combined_context}

            Generate a grounded research insight summary.
            """

            response = self.llm.generate(system_prompt, user_prompt)

            # 3️⃣ Update state
            state.notes.append(response)
            state.completed_subtopics.append(subtopic)
