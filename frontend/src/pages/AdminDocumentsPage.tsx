import { useEffect, useMemo, useState, type FormEvent } from 'react'

import {
  archiveDocument,
  deleteDocument,
  listDocuments,
  processAllDocuments,
  processDocument,
  uploadDocument,
} from '../api/documentsApi'
import { DocumentCard } from '../components/documents/DocumentCard'
import { EmptyState } from '../components/common/EmptyState'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { LoadingState } from '../components/common/LoadingState'
import { PageHeader } from '../components/common/PageHeader'
import type { DocumentListItem, ProcessAllResponse } from '../types/document'
import { getErrorMessage } from '../utils/errors'
import { formatStatus, getStatusClass } from '../utils/status'

export function AdminDocumentsPage() {
  const [documents, setDocuments] = useState<DocumentListItem[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [versionDate, setVersionDate] = useState('2025-11-24')
  const [uploadMessage, setUploadMessage] = useState<string | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [isUploading, setIsUploading] = useState(false)

  const [actionMessage, setActionMessage] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busyDocumentId, setBusyDocumentId] = useState<string | null>(null)
  const [isProcessingAll, setIsProcessingAll] = useState(false)
  const [processAllResult, setProcessAllResult] = useState<ProcessAllResponse | null>(null)

  const statusSummary = useMemo(() => {
    return documents.reduce<Record<string, number>>((summary, document) => {
      summary[document.status] = (summary[document.status] ?? 0) + 1
      return summary
    }, {})
  }, [documents])

  useEffect(() => {
    let cancelled = false

    listDocuments()
      .then((data) => {
        if (cancelled) {
          return
        }

        setDocuments(data)
        setError(null)
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        setError(getErrorMessage(error, 'Could not load documents.'))
      })
      .finally(() => {
        if (cancelled) {
          return
        }

        setIsLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [])

  async function refreshDocuments() {
    setIsLoading(true)
    setError(null)

    try {
      const data = await listDocuments()
      setDocuments(data)
    } catch (error) {
      setError(getErrorMessage(error, 'Could not load documents.'))
    } finally {
      setIsLoading(false)
    }
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!selectedFile) {
      setUploadError('Choose a DOCX file before uploading.')
      return
    }

    setIsUploading(true)
    setUploadMessage(null)
    setUploadError(null)
    setActionMessage(null)
    setActionError(null)

    try {
      const uploaded = await uploadDocument({
        file: selectedFile,
        title,
        versionDate,
      })

      setUploadMessage(`Uploaded "${uploaded.title}" successfully.`)
      setSelectedFile(null)
      setTitle('')
      await refreshDocuments()
    } catch (error) {
      setUploadError(getErrorMessage(error, 'Could not upload document.'))
    } finally {
      setIsUploading(false)
    }
  }

  async function handleProcess(document: DocumentListItem) {
    setBusyDocumentId(document.id)
    setActionMessage(null)
    setActionError(null)
    setProcessAllResult(null)

    try {
      const result = await processDocument(document.id)
      setActionMessage(
        `Processed "${document.title}". Chunks created: ${result.chunks_created}.`,
      )
      await refreshDocuments()
    } catch (error) {
      setActionError(getErrorMessage(error, 'Could not process document.'))
    } finally {
      setBusyDocumentId(null)
    }
  }

  async function handleArchive(document: DocumentListItem) {
    const confirmed = window.confirm(
      `Archive "${document.title}"? Employees will no longer see it.`,
    )

    if (!confirmed) {
      return
    }

    setBusyDocumentId(document.id)
    setActionMessage(null)
    setActionError(null)
    setProcessAllResult(null)

    try {
      await archiveDocument(document.id)
      setActionMessage(`Archived "${document.title}".`)
      await refreshDocuments()
    } catch (error) {
      setActionError(getErrorMessage(error, 'Could not archive document.'))
    } finally {
      setBusyDocumentId(null)
    }
  }

  async function handleDelete(document: DocumentListItem) {
    const confirmed = window.confirm(
      `Delete "${document.title}" permanently? This also deletes its chunks and stored file.`,
    )

    if (!confirmed) {
      return
    }

    setBusyDocumentId(document.id)
    setActionMessage(null)
    setActionError(null)
    setProcessAllResult(null)

    try {
      await deleteDocument(document.id)
      setActionMessage(`Deleted "${document.title}".`)
      await refreshDocuments()
    } catch (error) {
      setActionError(getErrorMessage(error, 'Could not delete document.'))
    } finally {
      setBusyDocumentId(null)
    }
  }

  async function handleProcessAll() {
    const confirmed = window.confirm(
      'Process all uploaded or failed documents? This may replace existing chunks for eligible documents.',
    )

    if (!confirmed) {
      return
    }

    setIsProcessingAll(true)
    setActionMessage(null)
    setActionError(null)
    setProcessAllResult(null)

    try {
      const result = await processAllDocuments()
      setProcessAllResult(result)
      setActionMessage(
        `Process-all finished. Processed: ${result.processed}, failed: ${result.failed}.`,
      )
      await refreshDocuments()
    } catch (error) {
      setActionError(getErrorMessage(error, 'Could not process all documents.'))
    } finally {
      setIsProcessingAll(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Admin document management"
        title="Admin Documents"
        description="Upload, process, archive, and delete legal source documents. These actions affect what employees can search and ask questions about."
        actions={
          <>
            <button
              className="secondary-button"
              type="button"
              onClick={() => {
                void refreshDocuments()
              }}
            >
              Refresh
            </button>

            <button
              className="primary-button"
              disabled={isProcessingAll}
              type="button"
              onClick={() => {
                void handleProcessAll()
              }}
            >
              {isProcessingAll ? 'Processing...' : 'Process all'}
            </button>
          </>
        }
      />

      <section className="card">
        <div className="table-header">
          <div>
            <p className="eyebrow">Upload source</p>
            <h2>Upload DOCX</h2>
            <p className="muted">
              Upload approved Word documents. The backend validates and stores
              the raw file before processing.
            </p>
          </div>
        </div>

        <form className="admin-upload-form" onSubmit={handleUpload}>
          <label>
            DOCX file
            <input
              accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              type="file"
              onChange={(event) => {
                setSelectedFile(event.target.files?.[0] ?? null)
              }}
            />
          </label>

          <label>
            Title
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Optional display title"
            />
          </label>

          <label>
            Version date
            <input
              type="date"
              value={versionDate}
              onChange={(event) => setVersionDate(event.target.value)}
            />
          </label>

          <button className="primary-button" disabled={isUploading} type="submit">
            {isUploading ? 'Uploading...' : 'Upload document'}
          </button>
        </form>

        {uploadMessage && <div className="success-message">{uploadMessage}</div>}
        {uploadError && <ErrorMessage message={uploadError} />}
      </section>

      {actionMessage && <div className="success-message">{actionMessage}</div>}
      {actionError && <ErrorMessage message={actionError} />}

      {processAllResult && (
        <section className="card">
          <p className="eyebrow">Process-all result</p>
          <h2>Batch processing summary</h2>

          <div className="process-summary">
            <span>Processed: {processAllResult.processed}</span>
            <span>Failed: {processAllResult.failed}</span>
          </div>

          {processAllResult.results.length > 0 && (
            <div className="process-result-list">
              {processAllResult.results.map((result) => (
                <div className="process-result-item" key={result.document_id}>
                  <strong>{result.title}</strong>
                  <span>{result.status}</span>
                  <span>{result.chunks_created} chunks</span>
                  {result.error && <span className="danger-text">{result.error}</span>}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      <section className="card">
        <div className="table-header">
          <div>
            <p className="eyebrow">All documents</p>
            <h2>Document registry</h2>
            <p className="muted">
              Admins can see uploaded, active, failed, and archived documents.
            </p>
          </div>

          <div className="summary-pills">
            {Object.entries(statusSummary).map(([status, count]) => (
              <span className={getStatusClass(status)} key={status}>
                {formatStatus(status)}: {count}
              </span>
            ))}
          </div>
        </div>

        {error && <ErrorMessage message={error} />}

        {isLoading && <LoadingState message="Loading admin documents..." />}

        {!isLoading && !error && documents.length === 0 && (
          <EmptyState
            title="No documents"
            message="Upload a DOCX file to start building the legal knowledge base."
          />
        )}

        {!isLoading && !error && documents.length > 0 && (
          <div className="admin-documents-list">
            {documents.map((document) => {
              const isBusy = busyDocumentId === document.id

              return (
                <DocumentCard
                  document={document}
                  key={document.id}
                  variant="admin"
                  actions={
                    <>
                      <button
                        className="secondary-button"
                        disabled={isBusy}
                        type="button"
                        onClick={() => {
                          void handleProcess(document)
                        }}
                      >
                        {isBusy ? 'Working...' : 'Process'}
                      </button>

                      <button
                        className="secondary-button"
                        disabled={isBusy || document.status === 'archived'}
                        type="button"
                        onClick={() => {
                          void handleArchive(document)
                        }}
                      >
                        Archive
                      </button>

                      <button
                        className="danger-button"
                        disabled={isBusy}
                        type="button"
                        onClick={() => {
                          void handleDelete(document)
                        }}
                      >
                        Delete
                      </button>
                    </>
                  }
                />
              )
            })}
          </div>
        )}
      </section>
    </div>
  )
}