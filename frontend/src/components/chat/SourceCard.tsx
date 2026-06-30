import type { ChatSource } from '../../types/chat'
import {
  formatCitationLabel,
  formatSourceTitle,
} from '../../utils/citations'
import { CitationBadge } from '../common/CitationBadge'

type SourceCardProps = {
  source: ChatSource
}

function formatScore(value: number): string {
  return value.toFixed(2)
}

export function SourceCard({ source }: SourceCardProps) {
  const citationLabel = formatCitationLabel(source.rank_position)

  return (
    <article className="source-card" id={`source-${source.rank_position}`}>
      <div className="source-card-header">
        <div className="source-heading-group">
          <div className="source-title-row">
            <CitationBadge
              label={citationLabel}
              title={`Source ${source.rank_position}`}
            />

            <div>
              <p className="source-rank">Rank #{source.rank_position}</p>
              <h3>{formatSourceTitle(source)}</h3>
              <p className="muted">{source.document_title}</p>
            </div>
          </div>
        </div>

        <div className="score-stack" aria-label="Retrieval scores">
          <span>Final: {formatScore(source.final_score)}</span>
          <span>Chat: {formatScore(source.chat_rank_score)}</span>
        </div>
      </div>

      {source.chapter_title && (
        <p className="source-chapter">{source.chapter_title}</p>
      )}

      <p className="source-preview">{source.preview}</p>

      {source.matched_by.length > 0 && (
        <div className="matched-by-list">
          {source.matched_by.map((match) => (
            <span key={match}>{match}</span>
          ))}
        </div>
      )}
    </article>
  )
}