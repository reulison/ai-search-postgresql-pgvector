from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    category: str | None = Field(default=None, max_length=120)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=20)
    category: str | None = Field(default=None, max_length=120)


class SearchResult(BaseModel):
    id: int
    content: str
    category: str | None
    distance: float


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
