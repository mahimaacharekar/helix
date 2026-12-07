import asyncio
import httpx
from retrieval.semantic import fetch_semantic_data

async def test():
    print("Testing Semantic Scholar fetch...")
    # Using a known DOI: 10.1038/s41586-020-2012-7 (COVID paper)
    doi = "https://doi.org/10.1038/s41586-020-2012-7"
    res = await fetch_semantic_data(doi)
    if res:
        print(f"Success: {res.get('title')}")
    else:
        print("Failed to fetch data from Semantic Scholar.")

if __name__ == '__main__':
    asyncio.run(test())
