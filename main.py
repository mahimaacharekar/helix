from agent.controller import AgentController

if __name__ == "__main__":
    question = input("Enter research question: ")

    controller = AgentController()
    state = controller.run(question)

    print("\n=== Structured Research Plan ===")
    print(state.plan.model_dump_json(indent=2))

    print("\n=== Research Insights ===")
    for i, note in enumerate(state.notes, 1):
        print(f"\nSubtopic {i}:")
        print(note)

    print("\n=== Completed Subtopics ===")
    print(state.completed_subtopics)
