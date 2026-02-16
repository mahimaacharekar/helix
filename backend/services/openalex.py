import httpx
from utils.helpers import reconstruct_abstract

BASE_URL = "https://api.openalex.org/works"


async def search_openalex(query: str, top_k: int = 5):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            BASE_URL,
            params={"search": query, "per_page": top_k}
        )
        data = response.json()

    papers = []

    for item in data.get("results", []):
        abstract = reconstruct_abstract(item.get("abstract_inverted_index"))

        papers.append({
            "title": item.get("display_name"),
            "doi": item.get("doi"),
            "abstract": abstract,
            "year": item.get("publication_year")
        })

    return papers
