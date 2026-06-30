import { useState, type FormEvent } from 'react'

import { submitFeedback } from '../../api/feedbackApi'
import { getErrorMessage } from '../../utils/errors'
import { ErrorMessage } from '../common/ErrorMessage'

type FeedbackFormProps = {
  questionLogId: string | null | undefined
}

export function FeedbackForm({ questionLogId }: FeedbackFormProps) {
  const [rating, setRating] = useState(5)
  const [comment, setComment] = useState('Answer was useful and sources were visible.')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!questionLogId) {
      setError('Ask a question before submitting feedback.')
      return
    }

    setIsSubmitting(true)
    setMessage(null)
    setError(null)

    try {
      await submitFeedback({
        question_log_id: questionLogId,
        rating,
        comment: comment.trim() ? comment.trim() : null,
      })

      setMessage('Feedback submitted successfully.')
    } catch (error) {
      setError(getErrorMessage(error, 'Could not submit feedback.'))
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className="card">
      <div className="feedback-layout">
        <div>
          <p className="eyebrow">Feedback</p>
          <h2>Rate this answer</h2>
          <p className="muted">
            Feedback is linked to the saved question log and can be reviewed by
            an admin.
          </p>
        </div>

        <form className="feedback-form" onSubmit={handleSubmit}>
          <label>
            Rating
            <select
              value={rating}
              onChange={(event) => setRating(Number(event.target.value))}
            >
              <option value={5}>5 — Very useful</option>
              <option value={4}>4 — Useful</option>
              <option value={3}>3 — Neutral</option>
              <option value={2}>2 — Weak</option>
              <option value={1}>1 — Not useful</option>
            </select>
          </label>

          <label>
            Comment
            <textarea
              value={comment}
              rows={3}
              onChange={(event) => setComment(event.target.value)}
            />
          </label>

          {message && <div className="success-message">{message}</div>}

          {error && <ErrorMessage message={error} />}

          <button
            className="secondary-button"
            disabled={isSubmitting}
            type="submit"
          >
            {isSubmitting ? 'Submitting...' : 'Submit feedback'}
          </button>
        </form>
      </div>
    </section>
  )
}