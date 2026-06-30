from pathlib import Path

import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient

from app.api import routes_documents
from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.legal_chunk import LegalChunk
from app.models.question_log import QuestionLog
from app.models.user import User
from app.security.password import hash_password, verify_password
from scripts.create_dev_user import upsert_dev_users


DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
def auth_users():
    db = SessionLocal()
    users = [
        User(
            email="auth-admin@example.com",
            hashed_password=hash_password("correct-password"),
            full_name="Auth Admin",
            role="admin",
            is_active=True,
        ),
        User(
            email="auth-employee@example.com",
            hashed_password=hash_password("correct-password"),
            full_name="Auth Employee",
            role="employee",
            is_active=True,
        ),
        User(
            email="auth-inactive@example.com",
            hashed_password=hash_password("correct-password"),
            full_name="Inactive User",
            role="employee",
            is_active=False,
        ),
    ]
    try:
        for user in users:
            db.add(user)
        db.commit()
        for user in users:
            db.refresh(user)

        yield users
    finally:
        for user in users:
            db.query(QuestionLog).filter(QuestionLog.user_id == user.id).delete()
            db.query(User).filter(User.id == user.id).delete()
        db.commit()
        db.close()


def _login(client: TestClient, *, email: str, password: str = "correct-password") -> dict:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()


def _create_docx(path: Path, paragraphs: list[str]) -> None:
    document = DocxDocument()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    document.save(path)


def test_create_dev_user_script_creates_admin_and_employee_without_duplicates() -> None:
    db = SessionLocal()
    try:
        db.query(User).filter(User.email.in_(["admin@example.com", "employee@example.com"])).delete(
            synchronize_session=False
        )
        db.commit()

        upsert_dev_users()
        upsert_dev_users()

        admin_users = db.query(User).filter(User.email == "admin@example.com").all()
        employee_users = db.query(User).filter(User.email == "employee@example.com").all()
        assert len(admin_users) == 1
        assert len(employee_users) == 1
        assert admin_users[0].role == "admin"
        assert admin_users[0].full_name == "Admin User"
        assert admin_users[0].is_active is True
        assert verify_password("admin123", admin_users[0].hashed_password) is True
        assert employee_users[0].role == "employee"
        assert employee_users[0].full_name == "Employee User"
        assert employee_users[0].is_active is True
        assert verify_password("employee123", employee_users[0].hashed_password) is True
    finally:
        db.query(User).filter(User.email.in_(["admin@example.com", "employee@example.com"])).delete(
            synchronize_session=False
        )
        db.commit()
        db.close()


def test_password_hash_and_verify_round_trip() -> None:
    hashed_password = hash_password("secret-password")

    assert hashed_password != "secret-password"
    assert verify_password("secret-password", hashed_password) is True
    assert verify_password("wrong-password", hashed_password) is False


def test_json_login_succeeds_for_admin_and_includes_user(auth_users) -> None:
    client = TestClient(app)

    response = client.post(
        "/auth/login",
        json={"email": "auth-admin@example.com", "password": "correct-password"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "auth-admin@example.com"
    assert body["user"]["full_name"] == "Auth Admin"
    assert body["user"]["role"] == "admin"
    assert body["user"]["is_active"] is True


def test_json_login_fails_for_wrong_password(auth_users) -> None:
    client = TestClient(app)

    response = client.post(
        "/auth/login",
        json={"email": "auth-admin@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_login_rejects_inactive_user(auth_users) -> None:
    client = TestClient(app)

    response = client.post(
        "/auth/login",
        json={"email": "auth-inactive@example.com", "password": "correct-password"},
    )

    assert response.status_code == 403


def test_auth_me_returns_current_user(auth_users) -> None:
    client = TestClient(app)
    token = _login(client, email="auth-employee@example.com")["access_token"]

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "auth-employee@example.com"
    assert body["role"] == "employee"
    assert body["is_active"] is True


def test_chat_ask_without_token_returns_401() -> None:
    client = TestClient(app)

    response = client.post("/chat/ask", json={"question": "CHAT_TEST_auth", "limit": 5})

    assert response.status_code == 401


def test_chat_ask_with_invalid_token_returns_401() -> None:
    client = TestClient(app)

    response = client.post(
        "/chat/ask",
        headers={"Authorization": "Bearer invalid-token"},
        json={"question": "CHAT_TEST_auth", "limit": 5},
    )

    assert response.status_code == 401


def test_employee_can_call_chat_ask(auth_users) -> None:
    client = TestClient(app)
    token = _login(client, email="auth-employee@example.com")["access_token"]
    question = "CHAT_TEST_employee_can_ask"

    try:
        response = client.post(
            "/chat/ask",
            headers={"Authorization": f"Bearer {token}"},
            json={"question": question, "limit": 5},
        )

        assert response.status_code == 200
        assert response.json()["question"] == question
    finally:
        db = SessionLocal()
        try:
            db.query(QuestionLog).filter(QuestionLog.question == question).delete()
            db.commit()
        finally:
            db.close()


def test_employee_cannot_upload_documents(auth_users, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        routes_documents,
        "get_settings",
        lambda: type("Settings", (), {"upload_dir": str(tmp_path)})(),
    )
    client = TestClient(app)
    token = _login(client, email="auth-employee@example.com")["access_token"]

    response = client.post(
        "/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("auth-upload.docx", b"PK\x03\x04content", DOCX_CONTENT_TYPE)},
    )

    assert response.status_code == 403


def test_admin_can_upload_documents(auth_users, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        routes_documents,
        "get_settings",
        lambda: type("Settings", (), {"upload_dir": str(tmp_path)})(),
    )
    client = TestClient(app)
    token = _login(client, email="auth-admin@example.com")["access_token"]

    response = client.post(
        "/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        data={"title": "Auth Upload"},
        files={"file": ("auth-upload.docx", b"PK\x03\x04content", DOCX_CONTENT_TYPE)},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Auth Upload"

    db = SessionLocal()
    try:
        document = db.query(Document).filter(Document.id == body["id"]).one_or_none()
        assert document is not None
        assert document.uploaded_by is not None
        assert document.uploaded_by.email == "auth-admin@example.com"
        db.delete(document)
        db.commit()
    finally:
        db.close()


def test_employee_cannot_process_documents(auth_users) -> None:
    client = TestClient(app)
    token = _login(client, email="auth-employee@example.com")["access_token"]

    response = client.post(
        "/documents/00000000-0000-0000-0000-000000000000/process",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_can_process_document_if_document_exists(auth_users, tmp_path) -> None:
    source_path = tmp_path / "auth-processing.docx"
    _create_docx(
        source_path,
        [
            "Глава 1. Проверка",
            "Статья 1. Проверочная статья",
            "Текст проверочной статьи.",
        ],
    )
    db = SessionLocal()
    document = Document(
        title="Auth Processing",
        file_name="auth-processing.docx",
        source_type="uploaded_docx",
        source_url=str(source_path),
        status="uploaded",
    )
    try:
        db.add(document)
        db.commit()
        db.refresh(document)
        document_id = document.id
    finally:
        db.close()

    client = TestClient(app)
    token = _login(client, email="auth-admin@example.com")["access_token"]
    try:
        response = client.post(
            f"/documents/{document_id}/process",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        assert response.json()["chunks_created"] == 1
    finally:
        db = SessionLocal()
        try:
            db.query(LegalChunk).filter(LegalChunk.document_id == document_id).delete()
            db.query(Document).filter(Document.id == document_id).delete()
            db.commit()
        finally:
            db.close()


def test_employee_cannot_rebuild_embeddings(auth_users) -> None:
    client = TestClient(app)
    token = _login(client, email="auth-employee@example.com")["access_token"]

    response = client.post(
        "/embeddings/rebuild",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_can_rebuild_embeddings(auth_users) -> None:
    client = TestClient(app)
    token = _login(client, email="auth-admin@example.com")["access_token"]

    response = client.post(
        "/embeddings/rebuild",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert "chunks_processed" in response.json()


def test_search_and_retrieval_endpoints_require_token() -> None:
    client = TestClient(app)

    search_response = client.get("/search", params={"query": "страхование"})
    retrieval_response = client.get("/retrieval/search", params={"query": "страхование"})
    embedding_search_response = client.get("/embeddings/search", params={"query": "страхование"})

    assert search_response.status_code == 401
    assert retrieval_response.status_code == 401
    assert embedding_search_response.status_code == 401
