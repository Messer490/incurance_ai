from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import routes_search
from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.legal_chunk import LegalChunk


@pytest.fixture(autouse=True)
def search_auth_override():
    app.dependency_overrides[routes_search.get_current_user] = lambda: SimpleNamespace(
        id=uuid4(),
        role="employee",
        is_active=True,
    )
    yield
    app.dependency_overrides.pop(routes_search.get_current_user, None)


@pytest.fixture
def search_records():
    db = SessionLocal()
    active_document = Document(
        title="Active Insurance Law",
        file_name="active-insurance.docx",
        source_type="uploaded_docx",
        status="active",
    )
    uploaded_document = Document(
        title="Uploaded Insurance Law",
        file_name="uploaded-insurance.docx",
        source_type="uploaded_docx",
        status="uploaded",
    )
    failed_document = Document(
        title="Failed Insurance Law",
        file_name="failed-insurance.docx",
        source_type="uploaded_docx",
        status="failed",
    )

    try:
        db.add_all([active_document, uploaded_document, failed_document])
        db.flush()

        chunks = [
            LegalChunk(
                document_id=active_document.id,
                chunk_index=0,
                chapter_title="Глава 1. Общие положения",
                article_number="803",
                article_title="Договор страхования",
                text="Страховой случай наступает при условиях, предусмотренных договором страхования.",
                text_hash="active-803",
                chunk_metadata={"source": "test"},
            ),
            LegalChunk(
                document_id=active_document.id,
                chunk_index=1,
                chapter_title="Глава 1. Общие положения",
                article_number="804",
                article_title="Страховая сумма",
                text="Страховая сумма определяется соглашением сторон.",
                text_hash="active-804",
                chunk_metadata={"source": "test"},
            ),
            LegalChunk(
                document_id=active_document.id,
                chunk_index=2,
                chapter_title="Глава 2. Проверка лимита",
                article_number="805",
                article_title="Страховая премия",
                text="Страховая премия уплачивается страхователем.",
                text_hash="active-805",
                chunk_metadata={"source": "test"},
            ),
            LegalChunk(
                document_id=uploaded_document.id,
                chunk_index=0,
                article_number="900",
                article_title="Uploaded hidden article",
                text="Страховой случай не должен возвращаться для uploaded документа.",
                text_hash="uploaded-900",
                chunk_metadata={"source": "test"},
            ),
            LegalChunk(
                document_id=failed_document.id,
                chunk_index=0,
                article_number="901",
                article_title="Failed hidden article",
                text="Страховой случай не должен возвращаться для failed документа.",
                text_hash="failed-901",
                chunk_metadata={"source": "test"},
            ),
        ]
        db.add_all(chunks)
        db.commit()

        yield {
            "active_document_id": active_document.id,
            "uploaded_document_id": uploaded_document.id,
            "failed_document_id": failed_document.id,
        }
    finally:
        for document in [active_document, uploaded_document, failed_document]:
            if document.id is not None:
                db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
                db.query(Document).filter(Document.id == document.id).delete()
        db.commit()
        db.close()


def test_search_returns_chunks_from_active_documents(search_records) -> None:
    client = TestClient(app)

    response = client.get(
        "/search",
        params={
            "query": "страховой случай",
            "document_id": str(search_records["active_document_id"]),
        },
    )

    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["document_id"] == str(search_records["active_document_id"])
    assert results[0]["article_number"] == "803"
    assert "Страховой случай" in results[0]["preview"]


def test_search_does_not_return_chunks_from_uploaded_or_failed_documents(search_records) -> None:
    client = TestClient(app)

    response = client.get("/search", params={"query": "hidden article"})

    assert response.status_code == 200
    assert response.json() == []


def test_search_by_article_title_works(search_records) -> None:
    client = TestClient(app)

    response = client.get(
        "/search",
        params={
            "query": "Договор страхования",
            "document_id": str(search_records["active_document_id"]),
        },
    )

    assert response.status_code == 200
    results = response.json()
    assert results[0]["article_number"] == "803"
    assert results[0]["score"] == 80


def test_search_by_article_number_works(search_records) -> None:
    client = TestClient(app)

    response = client.get(
        "/search",
        params={
            "query": "804",
            "document_id": str(search_records["active_document_id"]),
        },
    )

    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["article_number"] == "804"
    assert results[0]["score"] == 100


def test_search_empty_query_returns_400() -> None:
    client = TestClient(app)

    response = client.get("/search", params={"query": "   "})

    assert response.status_code == 400


def test_search_limit_parameter_works(search_records) -> None:
    client = TestClient(app)

    response = client.get(
        "/search",
        params={
            "query": "страховая",
            "limit": 2,
            "document_id": str(search_records["active_document_id"]),
        },
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
