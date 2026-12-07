"""
retrieval/semantic.py — Async Semantic Scholar enrichment.

Given a DOI from OpenAlex, fetches full metadata (title, abstract,
citation count, URL, year) from Semantic Scholar.
"""
import httpx
from config import SEMANTIC_SCHOLAR_BASE_URL, HTTP_TIMEOUT

_FIELDS = "title,abstract,citationCount,url,year"


async def fetch_semantic_data(doi: str | None) -> dict | None:
    """
    Fetch enriched paper metadata from Semantic Scholar by DOI.

    Returns None if the DOI is missing or the API call fails.
    """
    if not doi:
        return None

    clean_doi = doi.replace("https://doi.org/", "")

    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            response = await client.get(
                SEMANTIC_SCHOLAR_BASE_URL + clean_doi,
                params={"fields": _FIELDS},
            )

        if response.status_code != 200:
            return None
    except (httpx.RequestError, httpx.TimeoutException):
        return None

    return response.json()
