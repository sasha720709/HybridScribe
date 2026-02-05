from pydantic import BaseModel, HttpUrl, Field
from typing import List
from uuid import UUID, uuid4
from datetime import datetime
import pytz

jerusalem_tz = pytz.timezone("Asia/Jerusalem")


class MetaDataSchema(BaseModel):
    uuid_: UUID = Field(default_factory=uuid4)
    title: str
    author: str
    link: HttpUrl
    annotation: str
    doc_len: int
    is_active: bool = None
    created_at: datetime = datetime.now(tz=jerusalem_tz)


class FullArticleMinedSchema(BaseModel):
    metadata: MetaDataSchema
    text_full: str


class ArticleChunkSchema(BaseModel):
    parent_uuid: UUID
    chunk_index: int
    vector_index: int
    chunk_length: int
    text_content: str


class InvertedIndexSchema(BaseModel):
    term: str
    tf: int
    chunk_index: int


class TermDictionarySchema(BaseModel):
    term: str
    df: int


class PipelineOutputSchema(BaseModel):
    metadata: MetaDataSchema
    index_entries: List[InvertedIndexSchema]
    chunks: List[ArticleChunkSchema]
    raw_content: str
