from pathlib import Path
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.document import Document
from app.repositories.chunk_repository import ChunkRepository
from app.repositories.document_repository import DocumentRepository
from app.services.docx_parser import DocxParser, DocxParsingError
from app.services.legal_chunker import LegalChunker


class DocumentProcessingError(ValueError):
    pass


class DocumentNotFoundError(DocumentProcessingError):
    pass


class DocumentProcessingService:
    def __init__(
        self,
        *,
        document_repository: DocumentRepository | None = None,
        chunk_repository: ChunkRepository | None = None,
        parser: DocxParser | None = None,
        chunker: LegalChunker | None = None,
    ) -> None:
        self.document_repository = document_repository or DocumentRepository()
        self.chunk_repository = chunk_repository or ChunkRepository()
        self.parser = parser or DocxParser()
        self.chunker = chunker or LegalChunker()

    def process_document(self, db: Session, document_id: UUID) -> tuple[Document, int]:
        document = self.document_repository.get_by_id(db, document_id)
        if document is None:
            raise DocumentNotFoundError("Document not found.")

        try:
            self._validate_document(document)
            self.document_repository.update_status(db, document, "processing")

            source_path = Path(document.source_url or "")
            paragraphs = self.parser.parse_paragraphs(source_path)
            chunks = self.chunker.chunk(paragraphs)
            if not chunks:
                raise DocumentProcessingError("No legal chunks could be created from the document.")

            self.chunk_repository.delete_by_document_id(db, document.id)
            self.chunk_repository.bulk_create(db, document_id=document.id, chunks=chunks)
            self.document_repository.update_status(db, document, "active")

            db.commit()
            db.refresh(document)
            return document, len(chunks)
        except (DocxParsingError, DocumentProcessingError):
            db.rollback()
            self._mark_failed(db, document)
            raise
        except SQLAlchemyError:
            db.rollback()
            self._mark_failed(db, document)
            raise
        except Exception:
            db.rollback()
            self._mark_failed(db, document)
            raise

    def _validate_document(self, document: Document) -> None:
        if document.source_type != "uploaded_docx":
            raise DocumentProcessingError("Only uploaded_docx documents can be processed.")

        if not document.source_url:
            raise DocumentProcessingError("Document does not have a source file path.")

        source_path = Path(document.source_url)
        if not source_path.exists() or not source_path.is_file():
            raise DocumentProcessingError("Document source file does not exist.")

    def _mark_failed(self, db: Session, document: Document) -> None:
        try:
            self.document_repository.update_status(db, document, "failed")
            db.commit()
        except Exception:
            db.rollback()
