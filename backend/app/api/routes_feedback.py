from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.log_repository import LogRepository
from app.schemas.feedback_schema import FeedbackCreateRequest, FeedbackResponse
from app.security.dependencies import get_current_user


router = APIRouter(prefix="/feedback", tags=["feedback"])

log_repository = LogRepository()
feedback_repository = FeedbackRepository()


@router.post("", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def create_feedback(
    request: FeedbackCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeedbackResponse:
    question_log = log_repository.get_by_id(db, request.question_log_id)
    if question_log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question log not found.",
        )

    if current_user.role != "admin" and question_log.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot submit feedback for another user's question.",
        )

    feedback = feedback_repository.create_feedback(
        db,
        question_log_id=question_log.id,
        user_id=current_user.id,
        rating=request.rating,
        comment=request.comment,
    )

    return FeedbackResponse(
        id=feedback.id,
        question_log_id=feedback.question_log_id,
        user_id=feedback.user_id,
        rating=feedback.rating,
        comment=feedback.comment,
        created_at=feedback.created_at,
    )