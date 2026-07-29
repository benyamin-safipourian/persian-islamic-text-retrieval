from typing import Optional

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="User search query")
    top_k: int = Field(default=5, ge=1, le=20)
    initial_k: int = Field(default=20, ge=1, le=100)


class SearchResult(BaseModel):
    text_uid: str
    chunk_id: str
    author_id: Optional[str] = None
    author_name: Optional[str] = None
    book_id: Optional[str] = None
    book_title: Optional[str] = None
    version_id: Optional[str] = None
    source_path: Optional[str] = None
    chunk_index: Optional[int] = None
    language_hint: Optional[str] = None
    related_works: Optional[str] = None
    snippet: Optional[str] = None
    dense_score: float
    rerank_score: Optional[float] = None


class SearchResponse(BaseModel):
    query: str
    count: int
    results: list[SearchResult]


class HealthResponse(BaseModel):
    status: str
    collection: str
    reranker_available: bool
