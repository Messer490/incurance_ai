from uuid import UUID

from pydantic import BaseModel


class SearchResultResponse(BaseModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    preview: str
    score: int
