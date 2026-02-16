from pydantic import BaseModel
from typing import Optional, Literal

class SearchRequest(BaseModel):
    query: str
    year_from: Optional[int] = None
    min_citations: Optional[int] = 0
    top_k: Optional[int] = 5
    mode: Optional[Literal["executive", "argument_map", "research_tree"]] = "executive"

class Paper(BaseModel):
    title: str
    abstract: Optional[str]
    citation_count: int
    year: Optional[int]
    url: Optional[str]
