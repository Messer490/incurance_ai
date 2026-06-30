import uuid
from pathlib import Path

import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.legal_chunk import LegalChunk
from app.models.user import User
from app.security.jwt import create_access_token
from app.security.password import hash_password


@pytest.fixture
def document_management_users():
    suffix = uuid.uuid4().hex[:8]

    db = SessionLocal()
    admin = User(
        email=f"admin-doc-mgmt-{suffix}@example.com",
        hashed_password=hash_password("admin123"),
        full_name="Admin Document Management Test",
        role="admin",
        is_active=True,
    )
    employee = User(
        email=f"employee-doc-mgmt-{suffix}@example.com",
        hashed_password=hash_password("employee123"),
        full_name="Employee Document Management Test",
        role="employee",
        is_active=True,
    )

    try:
        db.add_all([admin, employee])
        db.commit()
        db.refresh(admin)
        db.refresh(employee)

        yield {
            "admin": admin,
            "employee": employee,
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
            "suffix": suffix,
        }
    finally:
        db.query(User).filter(User.id.in_([admin.id, employee.id])).delete(
            synchronize_session=False
        )
        db.commit()
        db.close()


def _create_docx(path: Path, paragraphs: list[str]) -> None:
    docx = DocxDocument()
    for paragraph in paragraphs:
        docx.add_paragraph(paragraph)
    docx.save(path)


@pytest.fixture
def uploaded_processable_document(document_management_users):
    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    suffix = document_management_users["suffix"]
    source_path = upload_dir / f"process-all-test-{suffix}.docx"

    _create_docx(
        source_path,
        [
            "Глава 1. Test Process All",
            "Статья 1. Тестовая статья",
            "Страховщик вправе отказать в страховой выплате в случаях, предусмотренных законом.",
        ],
    )

    db = SessionLocal()
    document = Document(
        title=f"PROCESS_ALL_TEST_{suffix}",
        file_name=f"process-all-test-{suffix}.docx",
        source_type="uploaded_docx",
        source_url=str(source_path),
        status="uploaded",
        uploaded_by_id=document_management_users["admin"].id,
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)

        yield {
            "document_id": document.id,
            "source_path": source_path,
            "suffix": suffix,
        }
    finally:
        db = SessionLocal()
        try:
            db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
            db.query(Document).filter(Document.id == document.id).delete()
            db.commit()
        finally:
            db.close()
        source_path.unlink(missing_ok=True)


@pytest.fixture
def active_deletable_document(document_management_users):
    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    suffix = document_management_users["suffix"]
    source_path = upload_dir / f"delete-test-{suffix}.docx"

    _create_docx(
        source_path,
        [
            "Глава 1. Delete Test",
            "Статья 1. Удаляемая статья",
            "Тестовый текст для проверки удаления документа.",
        ],
    )

    db = SessionLocal()
    document = Document(
        title=f"DELETE_TEST_{suffix}",
        file_name=f"delete-test-{suffix}.docx",
        source_type="uploaded_docx",
        source_url=str(source_path),
        status="active",
        uploaded_by_id=document_management_users["admin"].id,
    )

    try:
        db.add(document)
        db.flush()

        chunk = LegalChunk(
            document_id=document.id,
            chunk_index=0,
            chapter_title="Глава 1. Delete Test",
            article_number="1",
            article_title="Удаляемая статья",
            text="Тестовый текст для проверки удаления документа.",
            text_hash=f"delete-test-{suffix}",
            chunk_metadata={"source": "test"},
        )
        db.add(chunk)
        db.commit()
        db.refresh(document)
        db.refresh(chunk)

        yield {
            "document_id": document.id,
            "source_path": source_path,
            "suffix": suffix,
        }
    finally:
        db = SessionLocal()
        try:
            db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
            db.query(Document).filter(Document.id == document.id).delete()
            db.commit()
        finally:
            db.close()
        source_path.unlink(missing_ok=True)


def test_process_all_requires_admin_and_processes_uploaded_documents(
    document_management_users,
    uploaded_processable_document,
):
    client = TestClient(app)

    employee_response = client.post(
        "/documents/process-all",
        headers={"Authorization": f"Bearer {document_management_users['employee_token']}"},
    )

    assert employee_response.status_code == 403
    assert employee_response.json()["detail"] == "Insufficient permissions."

    admin_response = client.post(
        "/documents/process-all",
        headers={"Authorization": f"Bearer {document_management_users['admin_token']}"},
    )

    assert admin_response.status_code == 200
    body = admin_response.json()
    assert body["processed"] >= 1
    assert body["failed"] == 0

    target_result = next(
        result
        for result in body["results"]
        if result["document_id"] == str(uploaded_processable_document["document_id"])
    )

    assert target_result["status"] == "active"
    assert target_result["chunks_created"] >= 1
    assert target_result["error"] is None

    db = SessionLocal()
    try:
        document = db.get(Document, uploaded_processable_document["document_id"])
        chunk_count = (
            db.query(LegalChunk)
            .filter(LegalChunk.document_id == uploaded_processable_document["document_id"])
            .count()
        )
    finally:
        db.close()

    assert document is not None
    assert document.status == "active"
    assert chunk_count >= 1


def test_archive_and_delete_require_admin_and_delete_chunks_and_file(
    document_management_users,
    active_deletable_document,
):
    client = TestClient(app)
    document_id = active_deletable_document["document_id"]
    source_path = active_deletable_document["source_path"]

    employee_archive_response = client.post(
        f"/documents/{document_id}/archive",
        headers={"Authorization": f"Bearer {document_management_users['employee_token']}"},
    )

    assert employee_archive_response.status_code == 403
    assert employee_archive_response.json()["detail"] == "Insufficient permissions."

    admin_archive_response = client.post(
        f"/documents/{document_id}/archive",
        headers={"Authorization": f"Bearer {document_management_users['admin_token']}"},
    )

    assert admin_archive_response.status_code == 200
    assert admin_archive_response.json()["status"] == "archived"

    employee_detail_response = client.get(
        f"/documents/{document_id}",
        headers={"Authorization": f"Bearer {document_management_users['employee_token']}"},
    )

    assert employee_detail_response.status_code == 403
    assert employee_detail_response.json()["detail"] == "Document is not available."

    employee_delete_response = client.delete(
        f"/documents/{document_id}",
        headers={"Authorization": f"Bearer {document_management_users['employee_token']}"},
    )

    assert employee_delete_response.status_code == 403
    assert employee_delete_response.json()["detail"] == "Insufficient permissions."

    admin_delete_response = client.delete(
        f"/documents/{document_id}",
        headers={"Authorization": f"Bearer {document_management_users['admin_token']}"},
    )

    assert admin_delete_response.status_code == 200
    assert admin_delete_response.json()["deleted"] is True
    assert admin_delete_response.json()["id"] == str(document_id)

    admin_detail_after_delete_response = client.get(
        f"/documents/{document_id}",
        headers={"Authorization": f"Bearer {document_management_users['admin_token']}"},
    )

    assert admin_detail_after_delete_response.status_code == 404
    assert admin_detail_after_delete_response.json()["detail"] == "Document not found."

    assert not source_path.exists()

    db = SessionLocal()
    try:
        deleted_document = db.get(Document, document_id)
        chunk_count = db.query(LegalChunk).filter(LegalChunk.document_id == document_id).count()
    finally:
        db.close()

    assert deleted_document is None
    assert chunk_count == 0