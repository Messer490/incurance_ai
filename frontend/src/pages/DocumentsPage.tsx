import { useEffect, useState } from 'react'

import { listDocuments } from '../api/documentsApi'
import { DocumentCard } from '../components/documents/DocumentCard'
import { EmptyState } from '../components/common/EmptyState'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { LoadingState } from '../components/common/LoadingState'
import { PageHeader } from '../components/common/PageHeader'
import type { DocumentListItem } from '../types/document'
import { getErrorMessage } from '../utils/errors'

export function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentListItem[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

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

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Employee documents"
        title="Documents"
        description="Browse active legal documents available to the assistant. Employees only see documents that are ready for search and chat."
        actions={
          <button
            className="secondary-button"
            type="button"
            onClick={() => {
              void refreshDocuments()
            }}
          >
            Refresh
          </button>
        }
      />

      {error && <ErrorMessage message={error} />}

      {isLoading && <LoadingState message="Loading documents..." />}

      {!isLoading && !error && documents.length === 0 && (
        <EmptyState
          title="No active documents"
          message="There are no active documents available for this user yet."
        />
      )}

      {!isLoading && !error && documents.length > 0 && (
        <section className="card">
          <div className="table-header">
            <div>
              <h2>Available legal sources</h2>
              <p className="muted">
                {documents.length} document{documents.length === 1 ? '' : 's'} available
              </p>
            </div>
          </div>

          <div className="documents-grid">
            {documents.map((document) => (
              <DocumentCard document={document} key={document.id} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}