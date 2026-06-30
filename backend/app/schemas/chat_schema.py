from uuid import UUID

from pydantic import BaseModel, Field


class ChatAskRequest(BaseModel):
    question: str
    limit: int = Field(default=5, ge=1, le=10)


class ChatSourceResponse(BaseModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    article_number: str | None
    article_title: str | None
    chapter_title: str | None
    preview: str
    final_score: float
    chat_rank_score: float
    rank_position: int
    matched_by: list[str]


class ChatAskResponse(BaseModel):
    question_log_id: UUID
    question: str
    answer: str
    sources: list[ChatSourceResponse]
    retrieval_results_count: int