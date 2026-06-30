from uuid import UUID

from pydantic import BaseModel


class RetrievalResultResponse(BaseModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    preview: str
    keyword_score: float
    vector_score: float
    final_score: float
    matched_by: list[str]
