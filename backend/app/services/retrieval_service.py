from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.embedding_repository import EmbeddingRepository, VectorSearchRow
from app.services.embedding_service import EmbeddingService
from app.services.search_service import SearchResult, SearchService, SearchValidationError


KEYWORD_WEIGHT = 0.65
VECTOR_WEIGHT = 0.35


@dataclass
class RetrievalResult:
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    preview: str
    keyword_score: float
    vector_score: float
    final_score: float
    matched_by: list[str]


class RetrievalService:
    def __init__(
        self,
        *,
        search_service: SearchService | None = None,
        embedding_service: EmbeddingService | None = None,
        embedding_repository: EmbeddingRepository | None = None,
    ) -> None:
        self.search_service = search_service or SearchService()
        self.embedding_service = embedding_service or EmbeddingService()
        self.embedding_repository = embedding_repository or EmbeddingRepository()

    def search(
        self,
        db: Session,
        *,
        query: str,
        limit: int,
        document_id: UUID | None = None,
        article_number: str | None = None,
    ) -> list[RetrievalResult]:
        normalized_query = query.strip()
        if not normalized_query:
            raise SearchValidationError("Search query must not be empty.")

        keyword_results = self.search_service.search(
            db,
            query=normalized_query,
            limit=limit,
            document_id=document_id,
            article_number=article_number,
        )
        query_embedding = self.embedding_service.embed_text(normalized_query)
        vector_results = self.embedding_repository.search_by_embedding(
            db,
            query_embedding=query_embedding,
            limit=limit,
            document_id=document_id,
            article_number=article_number.strip() if article_number else None,
        )

        merged: dict[UUID, RetrievalResult] = {}

        for result in keyword_results:
            merged[result.chunk_id] = self._from_keyword_result(result)

        for result in vector_results:
            vector_score = self._vector_score(result.distance)
            existing = merged.get(result.chunk_id)
            if existing is None:
                merged[result.chunk_id] = self._from_vector_result(result, vector_score)
                continue

            existing.vector_score = vector_score
            existing.final_score = self._final_score(existing.keyword_score, existing.vector_score)
            if "vector" not in existing.matched_by:
                existing.matched_by.append("vector")

        return sorted(
            merged.values(),
            key=lambda item: (-item.final_score, item.document_title, item.chunk_index),
        )[:limit]

    def _from_keyword_result(self, result: SearchResult) -> RetrievalResult:
        return RetrievalResult(
            document_id=result.document_id,
            document_title=result.document_title,
            chunk_id=result.chunk_id,
            chunk_index=result.chunk_index,
            chapter_title=result.chapter_title,
            article_number=result.article_number,
            article_title=result.article_title,
            preview=result.preview,
            keyword_score=float(result.score),
            vector_score=0.0,
            final_score=self._final_score(float(result.score), 0.0),
            matched_by=["keyword"],
        )

    def _from_vector_result(self, result: VectorSearchRow, vector_score: float) -> RetrievalResult:
        return RetrievalResult(
            document_id=result.document_id,
            document_title=result.document_title,
            chunk_id=result.chunk_id,
            chunk_index=result.chunk_index,
            chapter_title=result.chapter_title,
            article_number=result.article_number,
            article_title=result.article_title,
            preview=self._build_preview(result.text),
            keyword_score=0.0,
            vector_score=vector_score,
            final_score=self._final_score(0.0, vector_score),
            matched_by=["vector"],
        )

    def _vector_score(self, distance: float) -> float:
        normalized_score = 100.0 * (1.0 - float(distance) / 2.0)
        return max(0.0, min(100.0, normalized_score))

    def _final_score(self, keyword_score: float, vector_score: float) -> float:
        return round(keyword_score * KEYWORD_WEIGHT + vector_score * VECTOR_WEIGHT, 4)

    def _build_preview(self, text: str, length: int = 250) -> str:
        preview = " ".join(text.split())
        if len(preview) <= length:
            return preview

        return f"{preview[:length].rstrip()}..."
