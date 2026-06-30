from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.legal_chunk import LegalChunk
from app.services.legal_chunker import LegalChunkData


class ChunkRepository:
    def delete_by_document_id(self, db: Session, document_id: UUID) -> None:
        db.execute(delete(LegalChunk).where(LegalChunk.document_id == document_id))

    def bulk_create(
        self,
        db: Session,
        *,
        document_id: UUID,
        chunks: Sequence[LegalChunkData],
    ) -> list[LegalChunk]:
        chunk_models = [
            LegalChunk(
                document_id=document_id,
                chunk_index=chunk.chunk_index,
                chapter_title=chunk.chapter_title,
                article_number=chunk.article_number,
                article_title=chunk.article_title,
                clause_number=chunk.clause_number,
                text=chunk.text,
                text_hash=chunk.text_hash,
                chunk_metadata=chunk.chunk_metadata,
            )
            for chunk in chunks
        ]
        db.add_all(chunk_models)
        return chunk_models

    def list_by_document_id(self, db: Session, document_id: UUID) -> list[LegalChunk]:
        return list(
            db.execute(
                select(LegalChunk)
                .where(LegalChunk.document_id == document_id)
                .order_by(LegalChunk.chunk_index)
            )
            .scalars()
            .all()
        )
