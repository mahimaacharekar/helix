from services.openalex import search_openalex
from services.semantic import fetch_semantic_data


async def retrieve_papers(query, year_from=None, min_citations=0, top_k=5):

    openalex_results = await search_openalex(query, top_k=top_k)

    enriched_papers = []

    for paper in openalex_results:
        semantic_data = await fetch_semantic_data(paper["doi"])

        if not semantic_data:
            continue

        if year_from and semantic_data.get("year") and semantic_data["year"] < year_from:
            continue

        if semantic_data.get("citationCount", 0) < min_citations:
            continue

        enriched_papers.append({
            "title": semantic_data.get("title"),
            "abstract": semantic_data.get("abstract"),
            "citation_count": semantic_data.get("citationCount", 0),
            "year": semantic_data.get("year"),
            "url": semantic_data.get("url")
        })

    enriched_papers.sort(
        key=lambda x: x["citation_count"],
        reverse=True
    )

    return enriched_papers
