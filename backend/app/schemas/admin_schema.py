from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class AdminQuestionLogListItemResponse(BaseModel):
    id: UUID
    user_id: UUID | None
    question: str
    answer_preview: str | None
    sources_count: int
    feedback_count: int
    created_at: datetime


class AdminQuestionLogDetailResponse(BaseModel):
    id: UUID
    user_id: UUID | None
    question: str
    answer: str | None
    used_sources: list[dict[str, Any]] | None
    sources_count: int
    feedback_count: int
    created_at: datetime


class AdminFeedbackItemResponse(BaseModel):
    id: UUID
    question_log_id: UUID
    user_id: UUID | None
    rating: int
    comment: str | None
    created_at: datetime