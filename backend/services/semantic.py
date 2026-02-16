import httpx

BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/"


async def fetch_semantic_data(doi: str):
    if not doi:
        return None

    clean_doi = doi.replace("https://doi.org/", "")

    async with httpx.AsyncClient() as client:
        response = await client.get(
            BASE_URL + clean_doi,
            params={
                "fields": "title,abstract,citationCount,url,year"
            }
        )

        if response.status_code != 200:
            return None

        return response.json()
