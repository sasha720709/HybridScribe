from pydantic import BaseModel
from typing import List
from uuid import UUID


class SearchResultSchema(BaseModel):
    uuid_: UUID
    title: str
    annotation: str
    link: str
    score: float
    best_chunk_id: int


class SearchResultListSchema(BaseModel):
    results: List[SearchResultSchema]


class SearchRequestSchema(BaseModel):
    query: str


class ArticleContentSchema(BaseModel):
    uuid_: UUID
    content: str
