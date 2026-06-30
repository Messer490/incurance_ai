import uuid

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.feedback import Feedback
from app.models.legal_chunk import LegalChunk
from app.models.question_log import QuestionLog
from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password
from app.services.embedding_service import EmbeddingService


@pytest.fixture
def auth_users():
    suffix = uuid.uuid4().hex[:8]

    db = SessionLocal()
    admin = User(
        email=f"admin-feedback-{suffix}@example.com",
        hashed_password=hash_password("admin123"),
        full_name="Admin Feedback Test",
        role="admin",
        is_active=True,
    )
    employee = User(
        email=f"employee-feedback-{suffix}@example.com",
        hashed_password=hash_password("employee123"),
        full_name="Employee Feedback Test",
        role="employee",
        is_active=True,
    )
    other_employee = User(
        email=f"other-feedback-{suffix}@example.com",
        hashed_password=hash_password("employee123"),
        full_name="Other Employee Feedback Test",
        role="employee",
        is_active=True,
    )

    try:
        db.add_all([admin, employee, other_employee])
        db.commit()
        db.refresh(admin)
        db.refresh(employee)
        db.refresh(other_employee)

        yield {
            "admin": admin,
            "employee": employee,
            "other_employee": other_employee,
            "admin_token": create_access_token(
                user_id=admin.id,
                email=admin.email,
                role=admin.role,
            ),
            "employee_token": create_access_token(
                user_id=employee.id,
                email=employee.email,
                role=employee.role,
            ),
            "other_employee_token": create_access_token(
                user_id=other_employee.id,
                email=other_employee.email,
                role=other_employee.role,
            ),
            "suffix": suffix,
        }
    finally:
        db.query(Feedback).filter(Feedback.user_id.in_([admin.id, employee.id, other_employee.id])).delete(
            synchronize_session=False
        )
        db.query(QuestionLog).filter(
            QuestionLog.question.like(f"FEEDBACK_TEST_{suffix}%")
        ).delete(synchronize_session=False)
        db.query(User).filter(User.id.in_([admin.id, employee.id, other_employee.id])).delete(
            synchronize_session=False
        )
        db.commit()
        db.close()


@pytest.fixture
def feedback_chat_source(auth_users):
    suffix = auth_users["suffix"]
    embedding_service = EmbeddingService()
    db = SessionLocal()

    document = Document(
        title=f"Feedback Test Law {suffix}",
        file_name=f"feedback-test-{suffix}.docx",
        source_type="uploaded_docx",
        status="active",
    )

    try:
        db.add(document)
        db.flush()

        text = (
            f"FEEDBACK_TEST_{suffix} Страховщик вправе отказать в страховой выплате "
            "в случаях, предусмотренных законом."
        )
        chunk = LegalChunk(
            document_id=document.id,
            chunk_index=0,
            chapter_title="Глава 1. Feedback Test",
            article_number="999",
            article_title="Отказ в страховой выплате",
            text=text,
            text_hash=f"feedback-test-{suffix}",
            chunk_metadata={"source": "test"},
            embedding=embedding_service.embed_text(text),
        )

        db.add(chunk)
        db.commit()
        db.refresh(document)
        db.refresh(chunk)

        yield {
            "document_id": document.id,
            "chunk_id": chunk.id,
            "question": f"FEEDBACK_TEST_{suffix} Когда страховщик может отказать в выплате?",
        }
    finally:
        db.query(Feedback).filter(Feedback.question_log_id.in_(
            db.query(QuestionLog.id).filter(QuestionLog.question.like(f"FEEDBACK_TEST_{suffix}%"))
        )).delete(synchronize_session=False)
        db.query(QuestionLog).filter(
            QuestionLog.question.like(f"FEEDBACK_TEST_{suffix}%")
        ).delete(synchronize_session=False)
        db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
        db.query(Document).filter(Document.id == document.id).delete()
        db.commit()
        db.close()


def test_feedback_flow_and_admin_logs(auth_users, feedback_chat_source):
    client = TestClient(app)

    chat_response = client.post(
        "/chat/ask",
        headers={"Authorization": f"Bearer {auth_users['employee_token']}"},
        json={
            "question": feedback_chat_source["question"],
            "limit": 5,
        },
    )

    assert chat_response.status_code == 200
    chat_body = chat_response.json()
    assert chat_body["question_log_id"]
    assert chat_body["sources"]

    feedback_response = client.post(
        "/feedback",
        headers={"Authorization": f"Bearer {auth_users['employee_token']}"},
        json={
            "question_log_id": chat_body["question_log_id"],
            "rating": 5,
            "comment": "Answer was useful and sources were visible.",
        },
    )

    assert feedback_response.status_code == 201
    feedback_body = feedback_response.json()
    assert feedback_body["question_log_id"] == chat_body["question_log_id"]
    assert feedback_body["rating"] == 5

    admin_logs_response = client.get(
        "/admin/logs",
        headers={"Authorization": f"Bearer {auth_users['admin_token']}"},
    )

    assert admin_logs_response.status_code == 200
    logs = admin_logs_response.json()
    target_log = next(
        item for item in logs if item["id"] == chat_body["question_log_id"]
    )
    assert target_log["feedback_count"] == 1
    assert target_log["sources_count"] >= 1

    detail_response = client.get(
        f"/admin/logs/{chat_body['question_log_id']}",
        headers={"Authorization": f"Bearer {auth_users['admin_token']}"},
    )

    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["id"] == chat_body["question_log_id"]
    assert detail["question"] == feedback_chat_source["question"]
    assert detail["feedback_count"] == 1
    assert detail["sources_count"] >= 1
    assert detail["used_sources"]

    admin_feedback_response = client.get(
        "/admin/feedback",
        headers={"Authorization": f"Bearer {auth_users['admin_token']}"},
    )

    assert admin_feedback_response.status_code == 200
    feedback_items = admin_feedback_response.json()
    assert any(item["id"] == feedback_body["id"] for item in feedback_items)


def test_employee_cannot_access_admin_logs_or_feedback(auth_users):
    client = TestClient(app)

    logs_response = client.get(
        "/admin/logs",
        headers={"Authorization": f"Bearer {auth_users['employee_token']}"},
    )

    feedback_response = client.get(
        "/admin/feedback",
        headers={"Authorization": f"Bearer {auth_users['employee_token']}"},
    )

    assert logs_response.status_code == 403
    assert logs_response.json()["detail"] == "Insufficient permissions."

    assert feedback_response.status_code == 403
    assert feedback_response.json()["detail"] == "Insufficient permissions."


def test_employee_cannot_submit_feedback_for_another_users_question(auth_users):
    db = SessionLocal()
    question_log = QuestionLog(
        user_id=auth_users["employee"].id,
        question=f"FEEDBACK_TEST_{auth_users['suffix']} original owner question",
        answer="Test answer.",
        used_sources=[],
    )

    try:
        db.add(question_log)
        db.commit()
        db.refresh(question_log)
    finally:
        db.close()

    client = TestClient(app)
    response = client.post(
        "/feedback",
        headers={"Authorization": f"Bearer {auth_users['other_employee_token']}"},
        json={
            "question_log_id": str(question_log.id),
            "rating": 5,
            "comment": "Trying to rate another user's answer.",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Cannot submit feedback for another user's question."


def test_feedback_invalid_rating_returns_422(auth_users):
    db = SessionLocal()
    question_log = QuestionLog(
        user_id=auth_users["employee"].id,
        question=f"FEEDBACK_TEST_{auth_users['suffix']} invalid rating question",
        answer="Test answer.",
        used_sources=[],
    )

    try:
        db.add(question_log)
        db.commit()
        db.refresh(question_log)
    finally:
        db.close()

    client = TestClient(app)
    response = client.post(
        "/feedback",
        headers={"Authorization": f"Bearer {auth_users['employee_token']}"},
        json={
            "question_log_id": str(question_log.id),
            "rating": 6,
            "comment": "Invalid rating.",
        },
    )

    assert response.status_code == 422