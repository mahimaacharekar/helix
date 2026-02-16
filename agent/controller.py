from agent.planner import Planner
from agent.executor import Executor
from agent.state import AgentState


class AgentController:
    def __init__(self):
        self.planner = Planner()
        self.executor = Executor()

    def run(self, user_query: str) -> AgentState:
        state = AgentState(user_query)

        # Step 1: Plan
        state.plan = self.planner.create_plan(user_query)

        # Step 2: Execute research
        self.executor.execute(state)

        return state
