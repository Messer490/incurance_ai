from datetime import date
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.document import Document
from app.repositories.document_repository import DocumentRepository
from app.utils.file_validation import (
    FileValidationError,
    derive_title_from_file_name,
    validate_docx_content_type,
    validate_docx_file_name,
    validate_docx_header,
)


CHUNK_SIZE_BYTES = 1024 * 1024


class DocumentLoader:
    def __init__(self, repository: DocumentRepository | None = None) -> None:
        self.repository = repository or DocumentRepository()

    async def upload_document(
        self,
        db: Session,
        *,
        file: UploadFile,
        upload_dir: Path,
        title: str | None,
        version_date: date | None,
        uploaded_by_id: UUID | None = None,
    ) -> Document:
        original_file_name = validate_docx_file_name(file.filename)
        validate_docx_content_type(file.content_type)

        resolved_title = title.strip() if title and title.strip() else derive_title_from_file_name(original_file_name)
        saved_path = await self._save_docx_file(file=file, upload_dir=upload_dir)

        try:
            return self.repository.create_uploaded_document(
                db,
                title=resolved_title,
                file_name=original_file_name,
                source_url=str(saved_path),
                version_date=version_date,
                uploaded_by_id=uploaded_by_id,
            )
        except SQLAlchemyError:
            db.rollback()
            self._delete_file_if_exists(saved_path)
            raise
        except Exception:
            db.rollback()
            self._delete_file_if_exists(saved_path)
            raise

    async def _save_docx_file(self, *, file: UploadFile, upload_dir: Path) -> Path:
        upload_dir.mkdir(parents=True, exist_ok=True)
        safe_path = self._build_unique_file_path(upload_dir)

        bytes_written = 0
        try:
            first_chunk = await file.read(CHUNK_SIZE_BYTES)
            validate_docx_header(first_chunk)

            with safe_path.open("xb") as output_file:
                output_file.write(first_chunk)
                bytes_written += len(first_chunk)

                while chunk := await file.read(CHUNK_SIZE_BYTES):
                    output_file.write(chunk)
                    bytes_written += len(chunk)

            if bytes_written == 0:
                raise FileValidationError("Uploaded file is empty.")

            return safe_path
        except Exception:
            self._delete_file_if_exists(safe_path)
            raise
        finally:
            await file.close()

    def _build_unique_file_path(self, upload_dir: Path) -> Path:
        resolved_upload_dir = upload_dir.resolve()

        for _ in range(10):
            candidate = resolved_upload_dir / f"{uuid4().hex}.docx"
            if candidate.parent != resolved_upload_dir:
                raise FileValidationError("Upload path is not allowed.")
            if not candidate.exists():
                return candidate

        raise FileValidationError("Could not allocate a unique uploaded file name.")

    def _delete_file_if_exists(self, path: Path) -> None:
        try:
            if path.exists() and path.is_file():
                path.unlink()
        except OSError:
            pass
