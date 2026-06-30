from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.embedding_repository import EmbeddingRepository
from app.schemas.embedding_schema import EmbeddingRebuildResponse, EmbeddingSearchResultResponse
from app.security.dependencies import get_current_user, require_admin
from app.models.user import User
from app.services.embedding_service import EmbeddingService


router = APIRouter(prefix="/embeddings", tags=["embeddings"])
embedding_service = EmbeddingService()
embedding_repository = EmbeddingRepository()


@router.post("/rebuild", response_model=EmbeddingRebuildResponse)
def rebuild_embeddings(
    force: bool = Query(
        default=False,
        description="When true, rebuild embeddings for all chunks instead of only missing embeddings.",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> EmbeddingRebuildResponse:
    _ = current_user
    chunks = embedding_repository.list_chunks_for_embedding(db, force=force)
    updated = 0

    try:
        for chunk in chunks:
            embedding = embedding_service.embed_text(chunk.text)
            embedding_repository.save_chunk_embedding(db, chunk, embedding)
            updated += 1

        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Embedding rebuild failed: {exc}",
        ) from exc

    return EmbeddingRebuildResponse(
        chunks_processed=len(chunks),
        chunks_updated=updated,
        force=force,
        provider=embedding_service.provider_name,
        model_name=embedding_service.model_name,
    )


@router.get("/search", response_model=list[EmbeddingSearchResultResponse])
def search_embeddings(
    query: str = Query(...),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[EmbeddingSearchResultResponse]:
    _ = current_user
    normalized_query = query.strip()
    if not normalized_query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query must not be empty.",
        )

    query_embedding = embedding_service.embed_text(normalized_query)
    rows = embedding_repository.search_by_embedding(db, query_embedding=query_embedding, limit=limit)

    return [
        EmbeddingSearchResultResponse(
            document_id=row.document_id,
            document_title=row.document_title,
            chunk_id=row.chunk_id,
            chunk_index=row.chunk_index,
            article_number=row.article_number,
            article_title=row.article_title,
            chapter_title=row.chapter_title,
            preview=_build_preview(row.text),
            distance=float(row.distance),
        )
        for row in rows
    ]


def _build_preview(text: str, length: int = 250) -> str:
    preview = " ".join(text.split())
    if len(preview) <= length:
        return preview

    return f"{preview[:length].rstrip()}..."
