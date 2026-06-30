from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.legal_chunk import LegalChunk


@dataclass(frozen=True)
class SearchRow:
    document_id: UUID
    document_title: str
    file_name: str
    chunk_id: UUID
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    text: str
    score: int


class SearchRepository:
    def search_chunks(
        self,
        db: Session,
        *,
        query: str,
        limit: int,
        document_id: UUID | None = None,
        article_number: str | None = None,
    ) -> list[SearchRow]:
        like_query = f"%{self._escape_like(query)}%"
        normalized_query = query.lower()

        article_number_exact = func.lower(LegalChunk.article_number) == normalized_query
        article_title_match = LegalChunk.article_title.ilike(like_query, escape="\\")
        text_match = LegalChunk.text.ilike(like_query, escape="\\")
        document_title_match = Document.title.ilike(like_query, escape="\\")
        file_name_match = Document.file_name.ilike(like_query, escape="\\")

        score = case(
            (article_number_exact, 100),
            (article_title_match, 80),
            (text_match, 60),
            (or_(document_title_match, file_name_match), 40),
            else_=0,
        ).label("score")

        conditions = [
            Document.status == "active",
            or_(
                article_number_exact,
                article_title_match,
                text_match,
                document_title_match,
                file_name_match,
            ),
        ]

        if document_id is not None:
            conditions.append(Document.id == document_id)

        if article_number:
            conditions.append(func.lower(LegalChunk.article_number) == article_number.lower())

        statement = (
            select(
                Document.id.label("document_id"),
                Document.title.label("document_title"),
                Document.file_name.label("file_name"),
                LegalChunk.id.label("chunk_id"),
                LegalChunk.chunk_index,
                LegalChunk.chapter_title,
                LegalChunk.article_number,
                LegalChunk.article_title,
                LegalChunk.text,
                score,
            )
            .join(Document, Document.id == LegalChunk.document_id)
            .where(*conditions)
            .order_by(score.desc(), Document.title.asc(), LegalChunk.chunk_index.asc())
            .limit(limit)
        )

        return [SearchRow(**row._mapping) for row in db.execute(statement).all()]

    def _escape_like(self, value: str) -> str:
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
