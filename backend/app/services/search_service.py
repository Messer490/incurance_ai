import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.search_repository import SearchRepository, SearchRow


PREVIEW_LENGTH = 250
WHITESPACE_RE = re.compile(r"\s+")


class SearchValidationError(ValueError):
    pass


@dataclass(frozen=True)
class SearchResult:
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    preview: str
    score: int


class SearchService:
    def __init__(self, repository: SearchRepository | None = None) -> None:
        self.repository = repository or SearchRepository()

    def search(
        self,
        db: Session,
        *,
        query: str,
        limit: int,
        document_id: UUID | None = None,
        article_number: str | None = None,
    ) -> list[SearchResult]:
        normalized_query = query.strip()
        if not normalized_query:
            raise SearchValidationError("Search query must not be empty.")

        rows = self.repository.search_chunks(
            db,
            query=normalized_query,
            limit=limit,
            document_id=document_id,
            article_number=article_number.strip() if article_number else None,
        )

        return [
            SearchResult(
                document_id=row.document_id,
                document_title=row.document_title,
                chunk_id=row.chunk_id,
                chunk_index=row.chunk_index,
                chapter_title=row.chapter_title,
                article_number=row.article_number,
                article_title=row.article_title,
                preview=self._build_preview(row, normalized_query),
                score=row.score,
            )
            for row in rows
        ]

    def _build_preview(self, row: SearchRow, query: str) -> str:
        text = WHITESPACE_RE.sub(" ", row.text).strip()
        if len(text) <= PREVIEW_LENGTH:
            return text

        match_index = text.lower().find(query.lower())
        if match_index == -1:
            return f"{text[:PREVIEW_LENGTH].rstrip()}..."

        half_window = PREVIEW_LENGTH // 2
        start = max(match_index - half_window, 0)
        end = min(start + PREVIEW_LENGTH, len(text))
        start = max(end - PREVIEW_LENGTH, 0)

        preview = text[start:end].strip()
        if start > 0:
            preview = f"...{preview}"
        if end < len(text):
            preview = f"{preview}..."

        return preview
