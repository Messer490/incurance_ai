from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentUploadResponse(BaseModel):
    id: UUID
    title: str
    file_name: str
    source_type: str
    version_date: date | None
    status: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentProcessResponse(BaseModel):
    document_id: UUID
    status: str
    chunks_created: int


class DocumentListItemResponse(BaseModel):
    id: UUID
    title: str
    file_name: str
    source_type: str
    version_date: date | None
    status: str
    uploaded_at: datetime
    created_at: datetime
    updated_at: datetime | None
    chunks_count: int


class DocumentDetailResponse(BaseModel):
    id: UUID
    title: str
    file_name: str
    source_type: str
    source_url: str | None = None
    version_date: date | None
    status: str
    uploaded_at: datetime
    created_at: datetime
    updated_at: datetime | None
    chunks_count: int


class DocumentStatusResponse(BaseModel):
    id: UUID
    status: str


class DocumentDeleteResponse(BaseModel):
    id: UUID
    deleted: bool


class ProcessAllDocumentResult(BaseModel):
    document_id: UUID
    title: str
    status: str
    chunks_created: int | None = None
    error: str | None = None


class ProcessAllDocumentsResponse(BaseModel):
    processed: int
    failed: int
    results: list[ProcessAllDocumentResult]


class LegalChunkResponse(BaseModel):
    id: UUID
    document_id: UUID
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    clause_number: str | None
    text: str
    text_hash: str | None
    chunk_metadata: dict | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)