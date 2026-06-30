import { apiRequest } from './client'
import type {
  DocumentArchiveResponse,
  DocumentDeleteResponse,
  DocumentDetail,
  DocumentListItem,
  DocumentProcessResponse,
  DocumentUploadResponse,
  LegalChunk,
  ProcessAllResponse,
} from '../types/document'

export function listDocuments(): Promise<DocumentListItem[]> {
  return apiRequest<DocumentListItem[]>('/documents')
}

export function getDocument(documentId: string): Promise<DocumentDetail> {
  return apiRequest<DocumentDetail>(`/documents/${documentId}`)
}

export function listDocumentChunks(documentId: string): Promise<LegalChunk[]> {
  return apiRequest<LegalChunk[]>(`/documents/${documentId}/chunks`)
}

export function uploadDocument(payload: {
  file: File
  title?: string
  versionDate?: string
}): Promise<DocumentUploadResponse> {
  const formData = new FormData()
  formData.append(
    'file',
    payload.file,
    payload.file.name,
  )

  if (payload.title?.trim()) {
    formData.append('title', payload.title.trim())
  }

  if (payload.versionDate) {
    formData.append('version_date', payload.versionDate)
  }

  return apiRequest<DocumentUploadResponse>('/documents/upload', {
    method: 'POST',
    body: formData,
  })
}

export function processDocument(documentId: string): Promise<DocumentProcessResponse> {
  return apiRequest<DocumentProcessResponse>(`/documents/${documentId}/process`, {
    method: 'POST',
  })
}

export function archiveDocument(documentId: string): Promise<DocumentArchiveResponse> {
  return apiRequest<DocumentArchiveResponse>(`/documents/${documentId}/archive`, {
    method: 'POST',
  })
}

export function deleteDocument(documentId: string): Promise<DocumentDeleteResponse> {
  return apiRequest<DocumentDeleteResponse>(`/documents/${documentId}`, {
    method: 'DELETE',
  })
}

export function processAllDocuments(force = false): Promise<ProcessAllResponse> {
  const query = force ? '?force=true' : ''

  return apiRequest<ProcessAllResponse>(`/documents/process-all${query}`, {
    method: 'POST',
  })
}