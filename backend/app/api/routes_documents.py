from datetime import date
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.repositories.chunk_repository import ChunkRepository
from app.repositories.document_repository import DocumentRepository
from app.schemas.document_schema import (
    DocumentDeleteResponse,
    DocumentDetailResponse,
    DocumentListItemResponse,
    DocumentProcessResponse,
    DocumentStatusResponse,
    DocumentUploadResponse,
    LegalChunkResponse,
    ProcessAllDocumentResult,
    ProcessAllDocumentsResponse,
)
from app.security.dependencies import get_current_user, require_admin
from app.services.document_loader import DocumentLoader
from app.services.document_processing_service import (
    DocumentNotFoundError,
    DocumentProcessingError,
    DocumentProcessingService,
)
from app.services.docx_parser import DocxParsingError
from app.utils.file_validation import FileValidationError


router = APIRouter(prefix="/documents", tags=["documents"])

document_loader = DocumentLoader()
document_processing_service = DocumentProcessingService()
document_repository = DocumentRepository()
chunk_repository = ChunkRepository()


def _to_document_list_item(document, chunks_count: int) -> DocumentListItemResponse:
    return DocumentListItemResponse(
        id=document.id,
        title=document.title,
        file_name=document.file_name,
        source_type=document.source_type,
        version_date=document.version_date,
        status=document.status,
        uploaded_at=document.uploaded_at,
        created_at=document.created_at,
        updated_at=document.updated_at,
        chunks_count=chunks_count,
    )


def _to_document_detail(
    document,
    *,
    chunks_count: int,
    include_source_url: bool,
) -> DocumentDetailResponse:
    return DocumentDetailResponse(
        id=document.id,
        title=document.title,
        file_name=document.file_name,
        source_type=document.source_type,
        source_url=document.source_url if include_source_url else None,
        version_date=document.version_date,
        status=document.status,
        uploaded_at=document.uploaded_at,
        created_at=document.created_at,
        updated_at=document.updated_at,
        chunks_count=chunks_count,
    )


def _validate_source_path_inside_upload_dir(
    *,
    source_url: str | None,
    upload_dir: Path,
) -> Path | None:
    if not source_url:
        return None

    source_path = Path(source_url).resolve()
    resolved_upload_dir = upload_dir.resolve()

    try:
        source_path.relative_to(resolved_upload_dir)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document source file path is outside upload directory.",
        ) from exc

    return source_path


def _delete_document_file_if_exists(
    *,
    source_url: str | None,
    upload_dir: Path,
) -> None:
    source_path = _validate_source_path_inside_upload_dir(
        source_url=source_url,
        upload_dir=upload_dir,
    )

    if source_path is None:
        return

    if not source_path.exists():
        return

    if not source_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document source path is not a file.",
        )

    try:
        source_path.unlink()
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete document source file.",
        ) from exc


@router.get("", response_model=list[DocumentListItemResponse])
def list_documents(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DocumentListItemResponse]:
    rows = document_repository.list_documents(
        db,
        user=current_user,
        status=status_filter,
        limit=limit,
        offset=offset,
    )

    return [
        _to_document_list_item(document, chunks_count)
        for document, chunks_count in rows
    ]


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    version_date: date | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> DocumentUploadResponse:
    settings = get_settings()

    try:
        document = await document_loader.upload_document(
            db,
            file=file,
            upload_dir=Path(settings.upload_dir),
            title=title,
            version_date=version_date,
            uploaded_by_id=current_user.id,
        )
    except FileValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create document record.",
        ) from exc
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save uploaded file.",
        ) from exc

    return DocumentUploadResponse.model_validate(document)


@router.post("/process-all", response_model=ProcessAllDocumentsResponse)
def process_all_documents(
    force: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> ProcessAllDocumentsResponse:
    _ = current_user

    documents = document_repository.list_processable_documents(
        db,
        force=force,
    )

    processed = 0
    failed = 0
    results: list[ProcessAllDocumentResult] = []

    for candidate in documents:
        try:
            document, chunks_created = document_processing_service.process_document(
                db,
                candidate.id,
            )
            processed += 1
            results.append(
                ProcessAllDocumentResult(
                    document_id=document.id,
                    title=document.title,
                    status=document.status,
                    chunks_created=chunks_created,
                    error=None,
                )
            )
        except Exception as exc:
            failed += 1

            refreshed_document = document_repository.get_by_id(db, candidate.id)
            results.append(
                ProcessAllDocumentResult(
                    document_id=candidate.id,
                    title=candidate.title,
                    status=refreshed_document.status if refreshed_document else "failed",
                    chunks_created=None,
                    error=str(exc),
                )
            )

    return ProcessAllDocumentsResponse(
        processed=processed,
        failed=failed,
        results=results,
    )


@router.post(
    "/{document_id}/process",
    response_model=DocumentProcessResponse,
)
def process_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> DocumentProcessResponse:
    _ = current_user

    try:
        document, chunks_created = document_processing_service.process_document(
            db,
            document_id,
        )
    except DocumentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (DocumentProcessingError, DocxParsingError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not process document.",
        ) from exc

    return DocumentProcessResponse(
        document_id=document.id,
        status=document.status,
        chunks_created=chunks_created,
    )


@router.post("/{document_id}/archive", response_model=DocumentStatusResponse)
def archive_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> DocumentStatusResponse:
    _ = current_user

    document = document_repository.get_by_id(db, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    try:
        document_repository.update_status(db, document, "archived")
        db.commit()
        db.refresh(document)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not archive document.",
        ) from exc

    return DocumentStatusResponse(
        id=document.id,
        status=document.status,
    )


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
def delete_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> DocumentDeleteResponse:
    _ = current_user

    settings = get_settings()
    document = document_repository.get_by_id(db, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    upload_dir = Path(settings.upload_dir)

    try:
        _delete_document_file_if_exists(
            source_url=document.source_url,
            upload_dir=upload_dir,
        )
        document_repository.delete_document(db, document)
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete document record.",
        ) from exc

    return DocumentDeleteResponse(
        id=document_id,
        deleted=True,
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document_detail(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentDetailResponse:
    document = document_repository.get_by_id(db, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    if current_user.role != "admin" and document.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Document is not available.",
        )

    chunks_count = document_repository.count_chunks(db, document_id)

    return _to_document_detail(
        document,
        chunks_count=chunks_count,
        include_source_url=current_user.role == "admin",
    )


@router.get(
    "/{document_id}/chunks",
    response_model=list[LegalChunkResponse],
)
def list_document_chunks(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[LegalChunkResponse]:
    document = document_repository.get_by_id(db, document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    if current_user.role != "admin" and document.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Document chunks are not available.",
        )

    chunks = chunk_repository.list_by_document_id(db, document_id)
    return [LegalChunkResponse.model_validate(chunk) for chunk in chunks]