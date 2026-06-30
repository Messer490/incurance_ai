from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import routes_retrieval
from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.legal_chunk import LegalChunk
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_service import RetrievalService


@pytest.fixture(autouse=True)
def retrieval_auth_override():
    app.dependency_overrides[routes_retrieval.get_current_user] = lambda: SimpleNamespace(
        id=uuid4(),
        role="employee",
        is_active=True,
    )
    yield
    app.dependency_overrides.pop(routes_retrieval.get_current_user, None)


@pytest.fixture
def retrieval_records():
    embedding_service = EmbeddingService()
    db = SessionLocal()
    active_document = Document(
        title="Hybrid Retrieval Test Law",
        file_name="hybrid-retrieval.docx",
        source_type="uploaded_docx",
        status="active",
    )
    uploaded_document = Document(
        title="Inactive Hybrid Retrieval Test Law",
        file_name="inactive-hybrid-retrieval.docx",
        source_type="uploaded_docx",
        status="uploaded",
    )
    try:
        db.add_all([active_document, uploaded_document])
        db.flush()

        duplicate_chunk = LegalChunk(
            document_id=active_document.id,
            chunk_index=0,
            chapter_title="Глава 1. Hybrid",
            article_number="700",
            article_title="Страховой случай",
            text="Страховой случай является основанием для выплаты.",
            text_hash="hybrid-700",
            chunk_metadata={"source": "test"},
            embedding=embedding_service.embed_text("Страховой случай"),
        )
        vector_only_chunk = LegalChunk(
            document_id=active_document.id,
            chunk_index=1,
            chapter_title="Глава 1. Hybrid",
            article_number="701",
            article_title="Vector only",
            text="Completely different visible text.",
            text_hash="hybrid-701",
            chunk_metadata={"source": "test"},
            embedding=embedding_service.embed_text("semantic-only-query"),
        )
        keyword_only_chunk = LegalChunk(
            document_id=active_document.id,
            chunk_index=2,
            chapter_title="Глава 1. Hybrid",
            article_number="702",
            article_title="Keyword only",
            text="уникальный keyword-only фрагмент без embedding",
            text_hash="hybrid-702",
            chunk_metadata={"source": "test"},
            embedding=None,
        )
        inactive_chunk = LegalChunk(
            document_id=uploaded_document.id,
            chunk_index=0,
            chapter_title="Глава 1. Inactive",
            article_number="800",
            article_title="Inactive",
            text="Страховой случай не должен возвращаться.",
            text_hash="hybrid-800",
            chunk_metadata={"source": "test"},
            embedding=embedding_service.embed_text("Страховой случай"),
        )
        db.add_all([duplicate_chunk, vector_only_chunk, keyword_only_chunk, inactive_chunk])
        db.commit()
        db.refresh(active_document)
        db.refresh(uploaded_document)
        db.refresh(duplicate_chunk)
        db.refresh(vector_only_chunk)
        db.refresh(keyword_only_chunk)
        db.refresh(inactive_chunk)

        yield {
            "active_document_id": active_document.id,
            "uploaded_document_id": uploaded_document.id,
            "duplicate_chunk_id": duplicate_chunk.id,
            "vector_only_chunk_id": vector_only_chunk.id,
            "keyword_only_chunk_id": keyword_only_chunk.id,
            "inactive_chunk_id": inactive_chunk.id,
        }
    finally:
        for document in [active_document, uploaded_document]:
            if document.id is not None:
                db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
                db.query(Document).filter(Document.id == document.id).delete()
        db.commit()
        db.close()


def test_hybrid_retrieval_returns_keyword_results(retrieval_records) -> None:
    client = TestClient(app)

    response = client.get(
        "/retrieval/search",
        params={
            "query": "keyword-only",
            "document_id": str(retrieval_records["active_document_id"]),
        },
    )

    assert response.status_code == 200
    results = response.json()
    assert any(result["chunk_id"] == str(retrieval_records["keyword_only_chunk_id"]) for result in results)
    keyword_result = next(
        result for result in results if result["chunk_id"] == str(retrieval_records["keyword_only_chunk_id"])
    )
    assert keyword_result["keyword_score"] > 0
    assert "keyword" in keyword_result["matched_by"]


def test_hybrid_retrieval_returns_vector_results_when_embeddings_exist(retrieval_records) -> None:
    client = TestClient(app)

    response = client.get(
        "/retrieval/search",
        params={
            "query": "semantic-only-query",
            "document_id": str(retrieval_records["active_document_id"]),
            "limit": 1,
        },
    )

    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["chunk_id"] == str(retrieval_records["vector_only_chunk_id"])
    assert results[0]["keyword_score"] == 0
    assert results[0]["vector_score"] > 0
    assert results[0]["matched_by"] == ["vector"]


def test_duplicate_chunk_from_keyword_and_vector_search_is_merged(retrieval_records) -> None:
    client = TestClient(app)

    response = client.get(
        "/retrieval/search",
        params={
            "query": "Страховой случай",
            "document_id": str(retrieval_records["active_document_id"]),
        },
    )

    assert response.status_code == 200
    results = response.json()
    chunk_ids = [result["chunk_id"] for result in results]
    assert chunk_ids.count(str(retrieval_records["duplicate_chunk_id"])) == 1

    duplicate_result = next(
        result for result in results if result["chunk_id"] == str(retrieval_records["duplicate_chunk_id"])
    )
    assert duplicate_result["keyword_score"] > 0
    assert duplicate_result["vector_score"] > 0
    assert duplicate_result["final_score"] > duplicate_result["keyword_score"] * 0.65
    assert duplicate_result["matched_by"] == ["keyword", "vector"]


def test_hybrid_retrieval_empty_query_returns_400() -> None:
    client = TestClient(app)

    response = client.get("/retrieval/search", params={"query": "   "})

    assert response.status_code == 400


def test_hybrid_retrieval_limit_validation_works() -> None:
    client = TestClient(app)

    response = client.get("/retrieval/search", params={"query": "страхование", "limit": 51})

    assert response.status_code == 422


def test_hybrid_retrieval_only_returns_active_documents(retrieval_records) -> None:
    client = TestClient(app)

    response = client.get("/retrieval/search", params={"query": "Страховой случай", "limit": 20})

    assert response.status_code == 200
    results = response.json()
    assert str(retrieval_records["inactive_chunk_id"]) not in {result["chunk_id"] for result in results}
    assert all(result["document_id"] != str(retrieval_records["uploaded_document_id"]) for result in results)


def test_vector_score_normalization() -> None:
    service = RetrievalService()

    assert service._vector_score(0.0) == 100.0
    assert service._vector_score(1.0) == 50.0
    assert service._vector_score(2.0) == 0.0
    assert service._vector_score(3.0) == 0.0
