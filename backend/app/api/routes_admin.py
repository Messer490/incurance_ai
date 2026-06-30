from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.log_repository import LogRepository
from app.schemas.admin_schema import (
    AdminFeedbackItemResponse,
    AdminQuestionLogDetailResponse,
    AdminQuestionLogListItemResponse,
)
from app.security.dependencies import require_admin


router = APIRouter(prefix="/admin", tags=["admin"])

log_repository = LogRepository()
feedback_repository = FeedbackRepository()


def _answer_preview(answer: str | None, max_length: int = 250) -> str | None:
    if answer is None:
        return None

    compact = " ".join(answer.split())
    if len(compact) <= max_length:
        return compact

    return f"{compact[:max_length].rstrip()}..."


def _sources_count(used_sources) -> int:
    if not used_sources:
        return 0
    return len(used_sources)


@router.get("/logs", response_model=list[AdminQuestionLogListItemResponse])
def list_question_logs(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[AdminQuestionLogListItemResponse]:
    _ = current_user

    rows = log_repository.list_question_logs(
        db,
        limit=limit,
        offset=offset,
        user_id=user_id,
    )

    return [
        AdminQuestionLogListItemResponse(
            id=log.id,
            user_id=log.user_id,
            question=log.question,
            answer_preview=_answer_preview(log.answer),
            sources_count=_sources_count(log.used_sources),
            feedback_count=feedback_count,
            created_at=log.created_at,
        )
        for log, feedback_count in rows
    ]


@router.get("/logs/{log_id}", response_model=AdminQuestionLogDetailResponse)
def get_question_log_detail(
    log_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> AdminQuestionLogDetailResponse:
    _ = current_user

    log = log_repository.get_by_id(db, log_id)
    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question log not found.",
        )

    feedback_count = log_repository.count_feedback_for_log(db, log.id)

    return AdminQuestionLogDetailResponse(
        id=log.id,
        user_id=log.user_id,
        question=log.question,
        answer=log.answer,
        used_sources=log.used_sources,
        sources_count=_sources_count(log.used_sources),
        feedback_count=feedback_count,
        created_at=log.created_at,
    )


@router.get("/feedback", response_model=list[AdminFeedbackItemResponse])
def list_feedback(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    question_log_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> list[AdminFeedbackItemResponse]:
    _ = current_user

    feedback_items = feedback_repository.list_feedback(
        db,
        limit=limit,
        offset=offset,
        question_log_id=question_log_id,
    )

    return [
        AdminFeedbackItemResponse(
            id=item.id,
            question_log_id=item.question_log_id,
            user_id=item.user_id,
            rating=item.rating,
            comment=item.comment,
            created_at=item.created_at,
        )
        for item in feedback_items
    ]