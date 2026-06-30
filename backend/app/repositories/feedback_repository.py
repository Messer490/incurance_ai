from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.feedback import Feedback


class FeedbackRepository:
    def create_feedback(
        self,
        db: Session,
        *,
        question_log_id: UUID,
        user_id: UUID,
        rating: int,
        comment: str | None = None,
    ) -> Feedback:
        feedback = Feedback(
            question_log_id=question_log_id,
            user_id=user_id,
            rating=rating,
            comment=comment,
        )
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        return feedback

    def list_feedback(
        self,
        db: Session,
        *,
        limit: int = 50,
        offset: int = 0,
        question_log_id: UUID | None = None,
    ) -> list[Feedback]:
        statement = (
            select(Feedback)
            .order_by(Feedback.created_at.desc())
            .limit(limit)
            .offset(offset)
        )

        if question_log_id is not None:
            statement = statement.where(Feedback.question_log_id == question_log_id)

        return list(db.execute(statement).scalars().all())