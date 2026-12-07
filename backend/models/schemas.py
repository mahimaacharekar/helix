"""
models/schemas.py — Pydantic request/response models for the API.
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal


class SearchRequest(BaseModel):
    query: str = Field(..., description="User's research question.")
    year_from: Optional[int] = Field(None, description="Exclude papers before this year.")
    min_citations: Optional[int] = Field(0, ge=0, description="Minimum citation count filter.")
    top_k: Optional[int] = Field(5, ge=1, le=20, description="Max number of papers to return.")
    mode: Optional[Literal["executive", "argument_map", "research_tree"]] = Field(
        "executive", description="Output synthesis mode."
    )


class Paper(BaseModel):
    title: Optional[str]
    abstract: Optional[str]
    citation_count: int = 0
    year: Optional[int]
    url: Optional[str]
