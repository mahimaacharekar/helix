from agent.planner import Planner
from agent.state import AgentState


class AgentController:
    def __init__(self):
        self.planner = Planner()

    def run(self, user_query: str) -> AgentState:
        # Initialize agent state
        state = AgentState(user_query)

        # Generate research plan
        state.plan = self.planner.create_plan(user_query)

        return state
