from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import routes_documents
from app.main import app


DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class FakeSession:
    def __init__(self) -> None:
        self.created_document = None
        self.was_committed = False
        self.was_rolled_back = False

    def add(self, document) -> None:
        self.created_document = document

    def commit(self) -> None:
        self.was_committed = True

    def refresh(self, document) -> None:
        document.id = uuid4()
        document.uploaded_at = datetime.now(timezone.utc)
        document.created_at = document.uploaded_at

    def rollback(self) -> None:
        self.was_rolled_back = True


@pytest.fixture
def upload_client(monkeypatch, tmp_path):
    fake_db = FakeSession()

    def override_get_db():
        yield fake_db

    monkeypatch.setattr(
        routes_documents,
        "get_settings",
        lambda: SimpleNamespace(upload_dir=str(tmp_path)),
    )
    app.dependency_overrides[routes_documents.get_db] = override_get_db
    app.dependency_overrides[routes_documents.require_admin] = lambda: SimpleNamespace(
        id=uuid4(),
        role="admin",
    )

    with TestClient(app) as client:
        yield client, tmp_path, fake_db

    app.dependency_overrides.clear()


def test_successful_docx_upload(upload_client) -> None:
    client, upload_dir, fake_db = upload_client

    response = client.post(
        "/documents/upload",
        data={"title": "Insurance Law", "version_date": "2025-11-24"},
        files={"file": ("law.docx", b"PK\x03\x04content", DOCX_CONTENT_TYPE)},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Insurance Law"
    assert body["file_name"] == "law.docx"
    assert body["source_type"] == "uploaded_docx"
    assert body["version_date"] == "2025-11-24"
    assert body["status"] == "uploaded"
    assert body["uploaded_at"]
    assert fake_db.was_committed is True

    saved_files = list(upload_dir.glob("*.docx"))
    assert len(saved_files) == 1
    assert saved_files[0].name != "law.docx"


def test_upload_derives_title_from_file_name(upload_client) -> None:
    client, _, _ = upload_client

    response = client.post(
        "/documents/upload",
        files={"file": ("civil-code.docx", b"PK\x03\x04content", DOCX_CONTENT_TYPE)},
    )

    assert response.status_code == 201
    assert response.json()["title"] == "civil-code"


def test_rejects_non_docx_file(upload_client) -> None:
    client, upload_dir, fake_db = upload_client

    response = client.post(
        "/documents/upload",
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )

    assert response.status_code == 400
    assert list(upload_dir.iterdir()) == []
    assert fake_db.created_document is None


def test_rejects_empty_docx_file(upload_client) -> None:
    client, upload_dir, fake_db = upload_client

    response = client.post(
        "/documents/upload",
        files={"file": ("empty.docx", b"", DOCX_CONTENT_TYPE)},
    )

    assert response.status_code == 400
    assert list(upload_dir.iterdir()) == []
    assert fake_db.created_document is None
