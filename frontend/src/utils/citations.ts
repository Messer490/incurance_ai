import type { ChatSource } from '../types/chat'

export function formatCitationLabel(rankPosition: number | null | undefined): string {
  if (!rankPosition || rankPosition < 1) {
    return '[?]'
  }

  return `[${rankPosition}]`
}

export function formatSourceTitle(source: ChatSource): string {
  const article = source.article_number
    ? `Article ${source.article_number}`
    : 'Legal source'

  if (source.article_title) {
    return `${article}: ${source.article_title}`
  }

  return article
}

export function formatSourceShortLabel(source: ChatSource): string {
  if (source.article_number) {
    return `Article ${source.article_number}`
  }

  return source.document_title
}