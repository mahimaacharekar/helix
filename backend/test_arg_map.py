import asyncio, traceback

async def test():
    try:
        from retrieval.pipeline import retrieve_papers
        papers = await retrieve_papers('AI ethics', top_k=3)
        research_text = "\n\n".join(
            f"Title: {p['title']}\nAbstract: {p['abstract']}"
            for p in papers
        ) or "No papers found."
        print(f"Got {len(papers)} papers. research_text length: {len(research_text)}")

        from modes.argument_map import generate_argument_map
        result = await generate_argument_map(research_text, 'AI ethics')
        print("SUCCESS:", result[:200])
    except Exception:
        traceback.print_exc()

asyncio.run(test())
