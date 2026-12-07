"""
retrieval/openalex.py — Async OpenAlex search.

Responsible only for querying the OpenAlex API and returning raw paper dicts.
Abstract reconstruction is delegated to utils.text.
"""
import httpx
from utils.text import reconstruct_abstract
from config import OPENALEX_BASE_URL, HTTP_TIMEOUT


async def search_openalex(
    query: str,
    top_k: int = 5,
    year_from: int = 2020,
) -> list[dict]:
    """
    Search OpenAlex for papers matching *query*.

    Returns a list of dicts with keys: title, doi, abstract, year.
    """
    params = {
        "search": query,
        "per_page": top_k,
        "filter": f"publication_year:>{year_from}",
    }

    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            response = await client.get(OPENALEX_BASE_URL, params=params)

        if response.status_code != 200:
            print(f"[OpenAlex] Non-200 response: {response.status_code}")
            return []
    except (httpx.RequestError, httpx.TimeoutException) as exc:
        print(f"[OpenAlex] Request failed: {exc}")
        return []

    data = response.json()
    papers: list[dict] = []

    for item in data.get("results", []):
        abstract = reconstruct_abstract(item.get("abstract_inverted_index"))
        papers.append(
            {
                "title": item.get("display_name"),
                "doi": item.get("doi"),
                "abstract": abstract,
                "year": item.get("publication_year"),
                "citation_count": item.get("cited_by_count", 0),
            }
        )

    return papers
