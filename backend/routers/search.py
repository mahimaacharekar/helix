from fastapi import APIRouter, HTTPException
from models.schemas import SearchRequest
from services.retrieval import retrieve_papers
from services.research_modes.mode_router import apply_mode

router = APIRouter()


@router.post("/")
async def search(request: SearchRequest):
    try:
        papers = await retrieve_papers(
            query=request.query,
            year_from=request.year_from,
            min_citations=request.min_citations,
            top_k=request.top_k
        )

        # synthesize research text from papers
        research_texts = []
        for p in papers:
            title = p.get("title", "")
            abstract = p.get("abstract", "")
            research_texts.append(f"Title: {title}\nAbstract: {abstract}")
        
        research_text = "\n\n".join(research_texts)
        if not research_text:
            research_text = "No papers found."

        formatted_output = apply_mode(request.mode, research_text)

        return {
            "papers": papers,
            "research": formatted_output
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
