import { useState, type FormEvent } from 'react'

import { askQuestion } from '../api/chatApi'
import { FeedbackForm } from '../components/chat/FeedbackForm'
import { SourceCard } from '../components/chat/SourceCard'
import { SourceReferenceStrip } from '../components/chat/SourceReferenceStrip'
import { AnswerText } from '../components/common/AnswerText'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { PageHeader } from '../components/common/PageHeader'
import type { ChatAskResponse } from '../types/chat'
import { getErrorMessage } from '../utils/errors'

const DEFAULT_QUESTION = 'Когда страховщик может отказать в выплате?'

export function ChatPage() {
  const [question, setQuestion] = useState(DEFAULT_QUESTION)
  const [limit, setLimit] = useState(5)
  const [response, setResponse] = useState<ChatAskResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isAsking, setIsAsking] = useState(false)

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const cleanQuestion = question.trim()

    if (!cleanQuestion) {
      setError('Question must not be empty.')
      return
    }

    setIsAsking(true)
    setError(null)

    try {
      const data = await askQuestion({
        question: cleanQuestion,
        limit,
      })

      setResponse(data)
    } catch (error) {
      setResponse(null)
      setError(getErrorMessage(error, 'Could not ask question.'))
    } finally {
      setIsAsking(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Legal assistant chat"
        title="Ask a legal question"
        description="Ask questions against uploaded and processed insurance legal documents. Answers are generated only from retrieved sources."
      />

      <section className="card">
        <form className="chat-form" onSubmit={handleAsk} noValidate>
          <label>
            Question
            <textarea
              value={question}
              rows={4}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask a question about insurance legislation..."
              required
            />
          </label>

          <div className="chat-form-row">
            <label>
              Sources limit
              <select
                value={limit}
                onChange={(event) => setLimit(Number(event.target.value))}
              >
                <option value={3}>3 sources</option>
                <option value={5}>5 sources</option>
                <option value={8}>8 sources</option>
                <option value={10}>10 sources</option>
              </select>
            </label>

            <button className="primary-button" disabled={isAsking} type="submit">
              {isAsking ? 'Searching...' : 'Ask question'}
            </button>
          </div>
        </form>
      </section>

      {error && <ErrorMessage message={error} />}

      {response && (
        <>
          <section className="card answer-card">
            <div className="answer-header">
              <div>
                <p className="eyebrow">Answer</p>
                <h2>{response.question}</h2>
              </div>

              <span className="source-count-badge">
                {response.retrieval_results_count} sources
              </span>
            </div>

            <SourceReferenceStrip sources={response.sources} />

            <AnswerText text={response.answer} />
          </section>

          <section className="card">
            <div className="table-header">
              <div>
                <p className="eyebrow">Retrieved sources</p>
                <h2>Source cards</h2>
                <p className="muted">
                  These chunks were used to build the answer.
                </p>
              </div>
            </div>

            <div className="sources-list">
              {response.sources.map((source) => (
                <SourceCard source={source} key={source.chunk_id} />
              ))}
            </div>
          </section>

          <FeedbackForm questionLogId={response.question_log_id} />
        </>
      )}
    </div>
  )
}