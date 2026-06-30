import type { AdminFeedbackItem } from '../../types/admin'
import { formatDateTime } from '../../utils/date'

type FeedbackItemCardProps = {
  item: AdminFeedbackItem
}

export function FeedbackItemCard({ item }: FeedbackItemCardProps) {
  return (
    <article className="feedback-item">
      <div className="feedback-item-header">
        <strong>Rating: {item.rating}/5</strong>
        <span>{formatDateTime(item.created_at)}</span>
      </div>

      <p>{item.comment || 'No comment provided.'}</p>

      <p className="muted">User: {item.user_id ?? 'unknown'}</p>
    </article>
  )
}