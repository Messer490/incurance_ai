import type { ChatSource } from '../../types/chat'
import {
  formatCitationLabel,
  formatSourceShortLabel,
} from '../../utils/citations'

type SourceReferenceStripProps = {
  sources: ChatSource[]
}

export function SourceReferenceStrip({ sources }: SourceReferenceStripProps) {
  if (sources.length === 0) {
    return null
  }

  return (
    <div className="source-reference-strip" aria-label="Sources used in answer">
      <div className="source-reference-header">
        <span>Sources used</span>
        <span>{sources.length} cited source{sources.length === 1 ? '' : 's'}</span>
      </div>

      <div className="source-reference-list">
        {sources.map((source) => {
          const citationLabel = formatCitationLabel(source.rank_position)
          const shortLabel = formatSourceShortLabel(source)

          return (
            <a
              className="source-reference-link"
              href={`#source-${source.rank_position}`}
              key={source.chunk_id}
              title={source.article_title || source.document_title}
            >
              <span>{citationLabel}</span>
              <strong>{shortLabel}</strong>
              <em>{source.document_title}</em>
            </a>
          )
        })}
      </div>
    </div>
  )
}