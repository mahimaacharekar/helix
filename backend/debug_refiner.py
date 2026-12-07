import asyncio
import json
from retrieval.refiner import decompose_query

async def test():
    query = "impact of climate change on coffee production"
    blueprint = await decompose_query(query)
    print(json.dumps(blueprint, indent=2))

if __name__ == "__main__":
    asyncio.run(test())
