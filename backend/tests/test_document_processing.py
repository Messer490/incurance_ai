from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from docx import Document as DocxDocument
from fastapi.testclient import TestClient

from app.api import routes_documents
from app.config import get_settings
from app.database import SessionLocal
from app.main import app
from app.models.document import Document
from app.models.legal_chunk import LegalChunk
from app.services.docx_parser import DocxParser
from app.services.legal_chunker import LegalChunker


def create_docx(path: Path, paragraphs: list[str]) -> None:
    document = DocxDocument()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    document.save(path)


def test_docx_parser_extracts_text_from_generated_docx(tmp_path) -> None:
    file_path = tmp_path / "sample.docx"
    create_docx(file_path, ["  Глава 40. Страхование  ", "", "Статья 803. Договор страхования"])

    paragraphs = DocxParser().parse_paragraphs(file_path)

    assert paragraphs == ["Глава 40. Страхование", "Статья 803. Договор страхования"]


def test_legal_chunker_detects_article_headings() -> None:
    paragraphs = [
        "Глава 40. Страхование",
        "Статья 803. Договор страхования",
        "По договору страхования одна сторона обязуется...",
        "Статья 809-1. Накопительное страхование",
        "Накопительное страхование предусматривает...",
    ]

    chunks = LegalChunker().chunk(paragraphs)

    assert len(chunks) == 2
    assert chunks[0].chunk_index == 0
    assert chunks[0].chapter_title == "Глава 40. Страхование"
    assert chunks[0].article_number == "803"
    assert chunks[0].article_title == "Договор страхования"
    assert "По договору страхования" in chunks[0].text
    assert chunks[1].article_number == "809-1"
    assert chunks[1].article_title == "Накопительное страхование"


def test_chapter_heading_does_not_get_appended_to_previous_article() -> None:
    paragraphs = [
        "Глава 1. Общие положения",
        "Статья 5. Previous article",
        "Text of article 5.",
        "Глава 2. New chapter",
        "Continuation of new chapter title",
        "Статья 6. Next article",
        "Text of article 6.",
    ]

    chunks = LegalChunker().chunk(paragraphs)

    assert len(chunks) == 2
    assert chunks[0].article_number == "5"
    assert "Глава 2" not in chunks[0].text
    assert chunks[1].article_number == "6"
    assert chunks[1].chapter_title is not None
    assert "Глава 2" in chunks[1].chapter_title
    assert "Continuation of new chapter title" in chunks[1].chapter_title


def test_legal_chunker_falls_back_without_article_headings() -> None:
    paragraphs = [
        "Общие положения страхования.",
        "Настоящий документ используется для внутренней проверки.",
    ]

    chunks = LegalChunker(max_chunk_length=1000).chunk(paragraphs)

    assert len(chunks) == 1
    assert chunks[0].article_number is None
    assert chunks[0].article_title is None
    assert chunks[0].chunk_metadata["chunk_type"] == "paragraph"


@pytest.mark.integration
def test_processing_endpoint_creates_chunks_and_reprocessing_replaces_them() -> None:
    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    source_path = upload_dir / "processing-test.docx"
    create_docx(
        source_path,
        [
            "Глава 40. Страхование",
            "Статья 803. Договор страхования",
            "По договору страхования одна сторона обязуется выплатить страховую сумму.",
            "Статья 809-1. Накопительное страхование",
            "Накопительное страхование содержит условие накопления.",
        ],
    )

    db = SessionLocal()
    document = Document(
        title="Processing Test",
        file_name="processing-test.docx",
        source_type="uploaded_docx",
        source_url=str(source_path),
        status="uploaded",
        uploaded_by_id=None,
    )
    try:
        db.add(document)
        db.commit()
        db.refresh(document)
        document_id = document.id
    finally:
        db.close()

    client = TestClient(app)
    app.dependency_overrides[routes_documents.require_admin] = lambda: SimpleNamespace(
        id=uuid4(),
        role="admin",
    )
    app.dependency_overrides[routes_documents.get_current_user] = lambda: SimpleNamespace(
        id=uuid4(),
        role="employee",
        is_active=True,
    )
    try:
        first_response = client.post(f"/documents/{document_id}/process")
        second_response = client.post(f"/documents/{document_id}/process")

        assert first_response.status_code == 200
        assert second_response.status_code == 200
        assert first_response.json()["chunks_created"] == 2
        assert second_response.json()["chunks_created"] == 2

        chunks_response = client.get(f"/documents/{document_id}/chunks")
        assert chunks_response.status_code == 200
        chunks = chunks_response.json()
        assert len(chunks) == 2
        assert chunks[0]["article_number"] == "803"
        assert chunks[1]["article_number"] == "809-1"

        db = SessionLocal()
        try:
            chunk_count = db.query(LegalChunk).filter(LegalChunk.document_id == document_id).count()
        finally:
            db.close()

        assert chunk_count == 2
    finally:
        app.dependency_overrides.pop(routes_documents.require_admin, None)
        app.dependency_overrides.pop(routes_documents.get_current_user, None)
        db = SessionLocal()
        try:
            db.query(LegalChunk).filter(LegalChunk.document_id == document_id).delete()
            db.query(Document).filter(Document.id == document_id).delete()
            db.commit()
        finally:
            db.close()
        source_path.unlink(missing_ok=True)
