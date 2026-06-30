from datetime import date
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.legal_chunk import LegalChunk
from app.models.user import User


class DocumentRepository:
    def create_uploaded_document(
        self,
        db: Session,
        *,
        title: str,
        file_name: str,
        source_url: str,
        version_date: date | None,
        uploaded_by_id: UUID | None = None,
    ) -> Document:
        document = Document(
            title=title,
            file_name=file_name,
            source_type="uploaded_docx",
            source_url=source_url,
            version_date=version_date,
            status="uploaded",
            uploaded_by_id=uploaded_by_id,
        )

        db.add(document)
        db.commit()
        db.refresh(document)
        return document

    def get_by_id(self, db: Session, document_id: UUID) -> Document | None:
        return db.execute(
            select(Document).where(Document.id == document_id)
        ).scalar_one_or_none()

    def get_visible_by_id(
        self,
        db: Session,
        *,
        document_id: UUID,
        user: User,
    ) -> Document | None:
        document = self.get_by_id(db, document_id)
        if document is None:
            return None

        if user.role == "admin":
            return document

        if document.status == "active":
            return document

        return None

    def list_documents(
        self,
        db: Session,
        *,
        user: User,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[tuple[Document, int]]:
        chunks_count = func.count(LegalChunk.id).label("chunks_count")

        statement = (
            select(Document, chunks_count)
            .outerjoin(LegalChunk, LegalChunk.document_id == Document.id)
            .group_by(Document.id)
            .order_by(Document.uploaded_at.desc())
            .limit(limit)
            .offset(offset)
        )

        if user.role == "admin":
            if status:
                statement = statement.where(Document.status == status)
        else:
            statement = statement.where(Document.status == "active")

        return list(db.execute(statement).all())

    def count_chunks(self, db: Session, document_id: UUID) -> int:
        return int(
            db.execute(
                select(func.count(LegalChunk.id)).where(
                    LegalChunk.document_id == document_id
                )
            ).scalar_one()
        )

    def update_status(self, db: Session, document: Document, status: str) -> Document:
        document.status = status
        db.add(document)
        db.flush()
        return document

    def delete_document(self, db: Session, document: Document) -> None:
        """
        Delete document safely.

        We explicitly delete legal_chunks first instead of relying only on
        database-level ON DELETE CASCADE. This avoids SQLAlchemy relationship
        synchronization problems when the document already has processed chunks.
        """
        db.execute(
            delete(LegalChunk).where(LegalChunk.document_id == document.id)
        )
        db.delete(document)
        db.flush()

    def list_processable_documents(
        self,
        db: Session,
        *,
        force: bool = False,
    ) -> list[Document]:
        statuses = ["uploaded", "failed"]
        if force:
            statuses.append("active")

        return list(
            db.execute(
                select(Document)
                .where(Document.status.in_(statuses))
                .order_by(Document.uploaded_at.asc())
            )
            .scalars()
            .all()
        )