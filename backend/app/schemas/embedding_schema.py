from uuid import UUID

from pydantic import BaseModel


class EmbeddingRebuildResponse(BaseModel):
    chunks_processed: int
    chunks_updated: int
    force: bool
    provider: str
    model_name: str | None


class EmbeddingSearchResultResponse(BaseModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    article_number: str | None
    article_title: str | None
    chapter_title: str | None
    preview: str
    distance: float
