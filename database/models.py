from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    Date,
    Boolean,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, DeclarativeBase
import uuid


class Base(DeclarativeBase):
    pass


class ArticleMetadata(Base):
    """The Hot layer for fast access to metadata"""

    __tablename__ = "metadata"

    uuid_ = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    author = Column(String(255))
    link = Column(Text, unique=True, nullable=False)
    annotation = Column(Text)
    doc_len = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(Date)

    chunks = relationship("ArticleChunk", back_populates="parent")


class TermDictionary(Base):
    """Global terms dicrionary"""

    __tablename__ = "term_dictionary"
    term_id = Column(Integer, primary_key=True, autoincrement=True)
    term = Column(String(100), unique=True, nullable=False)
    df = Column(Integer, default=0)

    postings = relationship("InvertedIndex", back_populates="term_entry")


class ArticleChunk(Base):
    """The 'Chunk' layer for granular vector search."""

    __tablename__ = "article_chunks"

    chunk_id = Column(Integer, primary_key=True, autoincrement=True)
    parent_uuid = Column(UUID(as_uuid=True), ForeignKey("metadata.uuid_"))
    chunk_index = Column(Integer)
    vector_index = Column(Integer)
    chunk_length = Column(Integer)

    parent = relationship("ArticleMetadata", back_populates="chunks")
    index_entries = relationship("InvertedIndex", back_populates="parent")


class InvertedIndex(Base):
    """The 'Logic' layer for BM25 keyword search."""

    __tablename__ = "inverted_index"

    term_id = Column(Integer, ForeignKey("term_dictionary.term_id"), primary_key=True)
    chunk_parent_id = Column(
        Integer, ForeignKey("article_chunks.chunk_id"), primary_key=True
    )
    tf = Column(Integer)

    parent = relationship("ArticleChunk", back_populates="index_entries")
    term_entry = relationship("TermDictionary", back_populates="postings")
