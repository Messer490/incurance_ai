import type { ReactNode } from 'react'

import type { DocumentListItem } from '../../types/document'
import { formatDate } from '../../utils/date'
import { formatStatus, getStatusClass } from '../../utils/status'

type DocumentCardProps = {
  document: DocumentListItem
  actions?: ReactNode
  variant?: 'default' | 'admin'
}

export function DocumentCard({
  document,
  actions,
  variant = 'default',
}: DocumentCardProps) {
  return (
    <article className={variant === 'admin' ? 'admin-document-row' : 'document-card'}>
      <div className={variant === 'admin' ? 'admin-document-main' : 'document-card-header'}>
        <div>
          <h3>{document.title}</h3>
          <p className="muted">{document.file_name}</p>
        </div>

        <span className={getStatusClass(document.status)}>
          {formatStatus(document.status)}
        </span>
      </div>

      <dl className="document-meta-grid">
        <div>
          <dt>Version date</dt>
          <dd>{formatDate(document.version_date)}</dd>
        </div>

        <div>
          <dt>Uploaded</dt>
          <dd>{formatDate(document.uploaded_at)}</dd>
        </div>

        <div>
          <dt>Chunks</dt>
          <dd>{document.chunks_count}</dd>
        </div>

        <div>
          <dt>Source type</dt>
          <dd>{document.source_type}</dd>
        </div>
      </dl>

      {actions && <div className="admin-document-actions">{actions}</div>}
    </article>
  )
}