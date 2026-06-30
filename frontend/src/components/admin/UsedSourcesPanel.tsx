import { formatCitationLabel } from '../../utils/citations'
import { JsonPreview } from './JsonPreview'

type UsedSourcesPanelProps = {
  value: unknown
}

type NormalizedUsedSource = {
  rankPosition: number
  preview: string
  chunkId: string | null
  documentId: string | null
  documentTitle: string
  articleNumber: string | null
  articleTitle: string
  chapterTitle: string | null
  finalScore: number | null
  chatRankScore: number | null
  matchedBy: string[]
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function asString(value: unknown): string | null {
  return typeof value === 'string' && value.trim() ? value : null
}

function asNumber(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

function asStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return []
  }

  return value.filter((item): item is string => typeof item === 'string')
}

function parseSources(value: unknown): unknown[] {
  if (Array.isArray(value)) {
    return value
  }

  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value)
      return Array.isArray(parsed) ? parsed : []
    } catch {
      return []
    }
  }

  return []
}

function normalizeSource(
  value: unknown,
  index: number,
): NormalizedUsedSource | null {
  if (!isRecord(value)) {
    return null
  }

  const rankPosition = asNumber(value.rank_position) ?? index + 1
  const articleNumber = asString(value.article_number)
  const articleTitle = asString(value.article_title) ?? 'Legal source'
  const documentTitle = asString(value.document_title) ?? 'Unknown document'

  return {
    rankPosition,
    preview: asString(value.preview) ?? 'No preview saved.',
    chunkId: asString(value.chunk_id),
    documentId: asString(value.document_id),
    documentTitle,
    articleNumber,
    articleTitle,
    chapterTitle: asString(value.chapter_title),
    finalScore: asNumber(value.final_score),
    chatRankScore: asNumber(value.chat_rank_score),
    matchedBy: asStringArray(value.matched_by),
  }
}

function formatScore(value: number | null): string {
  return value === null ? '—' : value.toFixed(2)
}

function formatTitle(source: NormalizedUsedSource): string {
  if (source.articleNumber) {
    return `Article ${source.articleNumber}: ${source.articleTitle}`
  }

  return source.articleTitle
}

export function UsedSourcesPanel({ value }: UsedSourcesPanelProps) {
  const sources = parseSources(value)
    .map((source, index) => normalizeSource(source, index))
    .filter((source): source is NormalizedUsedSource => source !== null)

  if (sources.length === 0) {
    return (
      <div className="used-sources-empty">
        <p className="muted">No used sources were saved for this log.</p>

        <details className="raw-json-details">
          <summary>Show raw value</summary>
          <JsonPreview value={value} />
        </details>
      </div>
    )
  }

  return (
    <div className="used-sources-panel">
      <div className="used-sources-summary">
        <span>{sources.length} saved source{sources.length === 1 ? '' : 's'}</span>
        <span>Readable view + raw JSON</span>
      </div>

      <div className="used-sources-list">
        {sources.map((source) => (
          <article className="used-source-card" key={`${source.chunkId}-${source.rankPosition}`}>
            <div className="used-source-header">
              <span className="used-source-citation">
                {formatCitationLabel(source.rankPosition)}
              </span>

              <div>
                <p className="source-rank">Rank #{source.rankPosition}</p>
                <h4>{formatTitle(source)}</h4>
                <p className="muted">{source.documentTitle}</p>
              </div>
            </div>

            {source.chapterTitle && (
              <p className="source-chapter">{source.chapterTitle}</p>
            )}

            <p className="source-preview">{source.preview}</p>

            <div className="used-source-meta">
              <span>Final: {formatScore(source.finalScore)}</span>
              <span>Chat: {formatScore(source.chatRankScore)}</span>
              {source.matchedBy.map((match) => (
                <span key={match}>{match}</span>
              ))}
            </div>

            {(source.chunkId || source.documentId) && (
              <dl className="used-source-ids">
                {source.chunkId && (
                  <div>
                    <dt>Chunk</dt>
                    <dd>{source.chunkId}</dd>
                  </div>
                )}

                {source.documentId && (
                  <div>
                    <dt>Document</dt>
                    <dd>{source.documentId}</dd>
                  </div>
                )}
              </dl>
            )}
          </article>
        ))}
      </div>

      <details className="raw-json-details">
        <summary>Show raw used sources JSON</summary>
        <JsonPreview value={value} />
      </details>
    </div>
  )
}