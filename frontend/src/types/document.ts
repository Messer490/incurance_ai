export type DocumentStatus =
  | 'uploaded'
  | 'processing'
  | 'active'
  | 'failed'
  | 'archived'

export interface DocumentListItem {
  id: string
  title: string
  file_name: string
  source_type: string
  version_date: string | null
  status: DocumentStatus
  uploaded_at: string
  created_at: string
  updated_at: string | null
  chunks_count: number
}

export interface DocumentDetail extends DocumentListItem {
  source_url: string | null
}

export interface DocumentUploadResponse {
  id: string
  title: string
  file_name: string
  source_type: string
  version_date: string | null
  status: string
  uploaded_at: string
}

export interface LegalChunk {
  id: string
  document_id: string
  chunk_index: number
  chapter_title: string | null
  article_number: string | null
  article_title: string | null
  clause_number: string | null
  text: string
  text_hash: string | null
  chunk_metadata: Record<string, unknown> | null
  created_at: string
}

export interface DocumentProcessResponse {
  document_id: string
  status: string
  chunks_created: number
}

export interface DocumentArchiveResponse {
  id: string
  status: 'archived'
}

export interface DocumentDeleteResponse {
  id: string
  deleted: boolean
}

export interface ProcessAllDocumentResult {
  document_id: string
  title: string
  status: string
  chunks_created: number
  error: string | null
}

export interface ProcessAllResponse {
  processed: number
  failed: number
  results: ProcessAllDocumentResult[]
}