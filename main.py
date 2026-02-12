from agent.controller import AgentController

if __name__ == "__main__":
    question = input("Enter research question: ")

    controller = AgentController()
    state = controller.run(question)

    print("\nStructured Research Plan:")
    print(state.plan.model_dump_json(indent=2))
