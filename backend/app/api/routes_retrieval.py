from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.retrieval_schema import RetrievalResultResponse
from app.security.dependencies import get_current_user
from app.models.user import User
from app.services.retrieval_service import RetrievalService
from app.services.search_service import SearchValidationError


router = APIRouter(prefix="/retrieval", tags=["retrieval"])
retrieval_service = RetrievalService()


@router.get("/search", response_model=list[RetrievalResultResponse])
def retrieval_search(
    query: str = Query(...),
    limit: int = Query(default=10, ge=1, le=50),
    document_id: UUID | None = Query(default=None),
    article_number: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RetrievalResultResponse]:
    _ = current_user
    try:
        results = retrieval_service.search(
            db,
            query=query,
            limit=limit,
            document_id=document_id,
            article_number=article_number,
        )
    except SearchValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return [RetrievalResultResponse(**result.__dict__) for result in results]
