from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.feedback import Feedback
from app.models.question_log import QuestionLog


class LogRepository:
    def create_question_log(
        self,
        db: Session,
        *,
        question: str,
        answer: str,
        used_sources: list[dict[str, Any]],
        user_id: UUID | None = None,
    ) -> QuestionLog:
        question_log = QuestionLog(
            user_id=user_id,
            question=question,
            answer=answer,
            used_sources=used_sources,
        )
        db.add(question_log)
        db.commit()
        db.refresh(question_log)
        return question_log

    def get_by_id(self, db: Session, log_id: UUID) -> QuestionLog | None:
        return db.execute(
            select(QuestionLog).where(QuestionLog.id == log_id)
        ).scalar_one_or_none()

    def list_question_logs(
        self,
        db: Session,
        *,
        limit: int = 50,
        offset: int = 0,
        user_id: UUID | None = None,
    ) -> list[tuple[QuestionLog, int]]:
        feedback_count = func.count(Feedback.id).label("feedback_count")

        statement = (
            select(QuestionLog, feedback_count)
            .outerjoin(Feedback, Feedback.question_log_id == QuestionLog.id)
            .group_by(QuestionLog.id)
            .order_by(QuestionLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )

        if user_id is not None:
            statement = statement.where(QuestionLog.user_id == user_id)

        return list(db.execute(statement).all())

    def count_feedback_for_log(self, db: Session, log_id: UUID) -> int:
        return int(
            db.execute(
                select(func.count(Feedback.id)).where(
                    Feedback.question_log_id == log_id
                )
            ).scalar_one()
        )