from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.legal_chunk import LegalChunk


@dataclass(frozen=True)
class VectorSearchRow:
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    text: str
    distance: float


class EmbeddingRepository:
    def list_chunks_missing_embeddings(self, db: Session) -> list[LegalChunk]:
        return self.list_chunks_for_embedding(db, force=False)

    def list_chunks_for_embedding(self, db: Session, *, force: bool = False) -> list[LegalChunk]:
        conditions = [Document.status == "active"]
        if not force:
            conditions.append(LegalChunk.embedding.is_(None))

        return list(
            db.execute(
                select(LegalChunk)
                .join(Document, Document.id == LegalChunk.document_id)
                .where(*conditions)
                .order_by(Document.title.asc(), LegalChunk.chunk_index.asc())
            )
            .scalars()
            .all()
        )

    def save_chunk_embedding(self, db: Session, chunk: LegalChunk, embedding: list[float]) -> None:
        chunk.embedding = embedding
        db.add(chunk)

    def search_by_embedding(
        self,
        db: Session,
        *,
        query_embedding: list[float],
        limit: int,
        document_id: UUID | None = None,
        article_number: str | None = None,
    ) -> list[VectorSearchRow]:
        distance = LegalChunk.embedding.l2_distance(query_embedding).label("distance")
        conditions = [
            Document.status == "active",
            LegalChunk.embedding.is_not(None),
        ]

        if document_id is not None:
            conditions.append(Document.id == document_id)

        if article_number:
            conditions.append(LegalChunk.article_number == article_number)

        statement = (
            select(
                Document.id.label("document_id"),
                Document.title.label("document_title"),
                LegalChunk.id.label("chunk_id"),
                LegalChunk.chunk_index,
                LegalChunk.chapter_title,
                LegalChunk.article_number,
                LegalChunk.article_title,
                LegalChunk.text,
                distance,
            )
            .join(Document, Document.id == LegalChunk.document_id)
            .where(*conditions)
            .order_by(distance.asc())
            .limit(limit)
        )

        return [VectorSearchRow(**row._mapping) for row in db.execute(statement).all()]
