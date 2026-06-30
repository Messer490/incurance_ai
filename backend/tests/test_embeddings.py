from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import routes_embeddings
from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.legal_chunk import LegalChunk
from app.services.embedding_service import (
    EMBEDDING_DIMENSION,
    EmbeddingService,
    SentenceTransformersEmbeddingProvider,
    create_embedding_provider,
)


class FakeSentenceTransformerModel:
    def __init__(self, vector: list[float]) -> None:
        self.vector = vector

    def encode(self, text: str, normalize_embeddings: bool = True):
        return FakeTensor(self.vector)


class FakeTensor:
    def __init__(self, vector: list[float]) -> None:
        self.vector = vector

    def tolist(self) -> list[float]:
        return self.vector


@pytest.fixture(autouse=True)
def admin_auth_override():
    app.dependency_overrides[routes_embeddings.require_admin] = lambda: SimpleNamespace(
        id=uuid4(),
        role="admin",
    )
    app.dependency_overrides[routes_embeddings.get_current_user] = lambda: SimpleNamespace(
        id=uuid4(),
        role="employee",
        is_active=True,
    )
    yield
    app.dependency_overrides.pop(routes_embeddings.require_admin, None)
    app.dependency_overrides.pop(routes_embeddings.get_current_user, None)


def test_embedding_generation_returns_fixed_vector_dimension() -> None:
    service = EmbeddingService()

    first = service.embed_text("страховой случай")
    second = service.embed_text("страховой случай")

    assert len(first) == EMBEDDING_DIMENSION
    assert first == second


def test_embedding_provider_factory_returns_deterministic_provider() -> None:
    provider = create_embedding_provider(
        provider_name="deterministic",
        model_name="unused",
        dimension=EMBEDDING_DIMENSION,
    )

    first = provider.embed("same legal text")
    second = provider.embed("same legal text")

    assert len(first) == EMBEDDING_DIMENSION
    assert first == second


def test_embedding_provider_factory_rejects_unknown_provider() -> None:
    with pytest.raises(ValueError, match="Unsupported embedding provider"):
        create_embedding_provider(
            provider_name="unknown",
            model_name="unused",
            dimension=EMBEDDING_DIMENSION,
        )


def test_sentence_transformers_provider_uses_configured_model_without_network(monkeypatch) -> None:
    expected_vector = [0.0] * EMBEDDING_DIMENSION
    expected_vector[0] = 1.0
    provider = SentenceTransformersEmbeddingProvider(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        dimension=EMBEDDING_DIMENSION,
    )

    monkeypatch.setattr(
        provider,
        "_load_model",
        lambda: FakeSentenceTransformerModel(expected_vector),
    )

    assert provider.embed("страховой случай") == expected_vector


@pytest.fixture
def embedding_document():
    db = SessionLocal()
    document = Document(
        title="Embedding Test Law",
        file_name="embedding-test.docx",
        source_type="uploaded_docx",
        status="active",
    )
    try:
        db.add(document)
        db.flush()
        chunk = LegalChunk(
            document_id=document.id,
            chunk_index=0,
            chapter_title="Глава 1. Проверка embeddings",
            article_number="100",
            article_title="Страховой случай",
            text="Страховой случай является основанием для страховой выплаты.",
            text_hash="embedding-test-100",
            chunk_metadata={"source": "test"},
        )
        db.add(chunk)
        db.commit()
        db.refresh(document)
        db.refresh(chunk)

        yield {"document_id": document.id, "chunk_id": chunk.id}
    finally:
        db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
        db.query(Document).filter(Document.id == document.id).delete()
        db.commit()
        db.close()


def test_rebuild_updates_chunks_with_null_embeddings(embedding_document) -> None:
    db = SessionLocal()
    try:
        existing_null_chunk_ids = [
            row[0]
            for row in db.query(LegalChunk.id)
            .filter(LegalChunk.embedding.is_(None), LegalChunk.id != embedding_document["chunk_id"])
            .all()
        ]
    finally:
        db.close()

    client = TestClient(app)
    try:
        response = client.post("/embeddings/rebuild")

        assert response.status_code == 200
        body = response.json()
        assert body["chunks_processed"] >= 1
        assert body["chunks_updated"] >= 1
        assert body["force"] is False
        assert body["provider"] == "deterministic"
        assert body["model_name"] is None

        db = SessionLocal()
        try:
            chunk = db.get(LegalChunk, embedding_document["chunk_id"])
            assert chunk is not None
            assert chunk.embedding is not None
            assert len(chunk.embedding) == EMBEDDING_DIMENSION
        finally:
            db.close()
    finally:
        db = SessionLocal()
        try:
            if existing_null_chunk_ids:
                db.query(LegalChunk).filter(LegalChunk.id.in_(existing_null_chunk_ids)).update(
                    {LegalChunk.embedding: None},
                    synchronize_session=False,
                )
            db.commit()
        finally:
            db.close()


def test_force_rebuild_updates_chunks_with_existing_embeddings(embedding_document) -> None:
    db = SessionLocal()
    try:
        chunk = db.get(LegalChunk, embedding_document["chunk_id"])
        assert chunk is not None
        chunk.embedding = [0.0] * EMBEDDING_DIMENSION
        db.add(chunk)
        db.commit()
    finally:
        db.close()

    client = TestClient(app)
    response = client.post("/embeddings/rebuild", params={"force": "true"})

    assert response.status_code == 200
    body = response.json()
    assert body["chunks_processed"] >= 1
    assert body["chunks_updated"] >= 1
    assert body["force"] is True
    assert body["provider"] == "deterministic"
    assert body["model_name"] is None

    db = SessionLocal()
    try:
        chunk = db.get(LegalChunk, embedding_document["chunk_id"])
        assert chunk is not None
        assert chunk.embedding is not None
        assert len(chunk.embedding) == EMBEDDING_DIMENSION
        assert any(value != 0.0 for value in chunk.embedding)
    finally:
        db.close()


@pytest.fixture
def embedding_filter_documents():
    db = SessionLocal()
    documents: list[Document] = []
    chunks: dict[str, LegalChunk] = {}
    try:
        for status in ["active", "uploaded", "failed", "archived"]:
            document = Document(
                title=f"Embedding Filter {status}",
                file_name=f"embedding-filter-{status}.docx",
                source_type="uploaded_docx",
                status=status,
            )
            db.add(document)
            db.flush()

            chunk = LegalChunk(
                document_id=document.id,
                chunk_index=0,
                article_number=f"filter-{status}",
                article_title=f"Embedding filter {status}",
                text=f"Embedding filter chunk for {status} document.",
                text_hash=f"embedding-filter-{status}",
                chunk_metadata={"source": "test"},
            )
            db.add(chunk)
            db.flush()

            documents.append(document)
            chunks[status] = chunk

        db.commit()
        for document in documents:
            db.refresh(document)
        for chunk in chunks.values():
            db.refresh(chunk)

        yield {
            "document_ids": [document.id for document in documents],
            "chunk_ids": {status: chunk.id for status, chunk in chunks.items()},
        }
    finally:
        for document in documents:
            db.query(LegalChunk).filter(LegalChunk.document_id == document.id).delete()
            db.query(Document).filter(Document.id == document.id).delete()
        db.commit()
        db.close()


def test_rebuild_only_updates_active_documents_with_null_embeddings(embedding_filter_documents) -> None:
    client = TestClient(app)

    response = client.post("/embeddings/rebuild")

    assert response.status_code == 200
    body = response.json()
    assert body["force"] is False
    assert body["provider"] == "deterministic"
    assert body["model_name"] is None

    db = SessionLocal()
    try:
        active_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["active"])
        uploaded_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["uploaded"])
        failed_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["failed"])
        archived_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["archived"])

        assert active_chunk.embedding is not None
        assert uploaded_chunk.embedding is None
        assert failed_chunk.embedding is None
        assert archived_chunk.embedding is None
    finally:
        db.close()


def test_force_rebuild_updates_all_active_documents_only(embedding_filter_documents) -> None:
    db = SessionLocal()
    try:
        active_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["active"])
        uploaded_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["uploaded"])
        failed_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["failed"])
        archived_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["archived"])

        for chunk in [active_chunk, uploaded_chunk, failed_chunk, archived_chunk]:
            chunk.embedding = [0.0] * EMBEDDING_DIMENSION
            db.add(chunk)
        db.commit()
    finally:
        db.close()

    client = TestClient(app)
    response = client.post("/embeddings/rebuild", params={"force": "true"})

    assert response.status_code == 200
    body = response.json()
    assert body["force"] is True
    assert body["provider"] == "deterministic"
    assert body["model_name"] is None

    db = SessionLocal()
    try:
        active_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["active"])
        uploaded_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["uploaded"])
        failed_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["failed"])
        archived_chunk = db.get(LegalChunk, embedding_filter_documents["chunk_ids"]["archived"])

        assert any(value != 0.0 for value in active_chunk.embedding)
        assert list(uploaded_chunk.embedding) == [0.0] * EMBEDDING_DIMENSION
        assert list(failed_chunk.embedding) == [0.0] * EMBEDDING_DIMENSION
        assert list(archived_chunk.embedding) == [0.0] * EMBEDDING_DIMENSION
    finally:
        db.close()


def test_deterministic_provider_reports_public_metadata() -> None:
    service = EmbeddingService()

    assert service.provider_name == "deterministic"
    assert service.model_name is None


def test_vector_search_returns_results_with_non_null_embeddings(embedding_document) -> None:
    service = EmbeddingService()
    db = SessionLocal()
    try:
        chunk = db.get(LegalChunk, embedding_document["chunk_id"])
        assert chunk is not None
        chunk.embedding = service.embed_text(chunk.text)
        db.add(chunk)
        db.commit()
    finally:
        db.close()

    client = TestClient(app)
    response = client.get("/embeddings/search", params={"query": "страховой случай", "limit": 5})

    assert response.status_code == 200
    results = response.json()
    assert results
    assert any(result["chunk_id"] == str(embedding_document["chunk_id"]) for result in results)
    assert all(result["distance"] is not None for result in results)


def test_embedding_search_empty_query_returns_400() -> None:
    client = TestClient(app)

    response = client.get("/embeddings/search", params={"query": "   "})

    assert response.status_code == 400


def test_embedding_search_limit_validation_works() -> None:
    client = TestClient(app)

    response = client.get("/embeddings/search", params={"query": "страхование", "limit": 51})

    assert response.status_code == 422
