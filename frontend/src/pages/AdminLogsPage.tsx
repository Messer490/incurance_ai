import { useEffect, useMemo, useState } from 'react'

import { getAdminLog, listAdminFeedback, listAdminLogs } from '../api/adminApi'
import { FeedbackItemCard } from '../components/admin/FeedbackItemCard'
import { UsedSourcesPanel } from '../components/admin/UsedSourcesPanel'
import { AnswerText } from '../components/common/AnswerText'
import { EmptyState } from '../components/common/EmptyState'
import { ErrorMessage } from '../components/common/ErrorMessage'
import { LoadingState } from '../components/common/LoadingState'
import { PageHeader } from '../components/common/PageHeader'
import type {
  AdminFeedbackItem,
  AdminQuestionLogDetail,
  AdminQuestionLogListItem,
} from '../types/admin'
import { formatDateTime } from '../utils/date'
import { getErrorMessage } from '../utils/errors'

export function AdminLogsPage() {
  const [logs, setLogs] = useState<AdminQuestionLogListItem[]>([])
  const [feedback, setFeedback] = useState<AdminFeedbackItem[]>([])
  const [selectedLogId, setSelectedLogId] = useState<string | null>(null)
  const [selectedLog, setSelectedLog] = useState<AdminQuestionLogDetail | null>(null)

  const [isLoadingLogs, setIsLoadingLogs] = useState(true)
  const [isLoadingFeedback, setIsLoadingFeedback] = useState(true)
  const [isLoadingDetail, setIsLoadingDetail] = useState(false)

  const [logsError, setLogsError] = useState<string | null>(null)
  const [feedbackError, setFeedbackError] = useState<string | null>(null)
  const [detailError, setDetailError] = useState<string | null>(null)

  const selectedLogFeedback = useMemo(() => {
    if (!selectedLog) {
      return []
    }

    return feedback.filter((item) => item.question_log_id === selectedLog.id)
  }, [feedback, selectedLog])

  function selectLog(logId: string) {
    if (logId === selectedLogId) {
      return
    }

    setSelectedLogId(logId)
    setSelectedLog(null)
    setIsLoadingDetail(true)
    setDetailError(null)
  }

  useEffect(() => {
    let cancelled = false

    listAdminLogs()
      .then((data) => {
        if (cancelled) {
          return
        }

        setLogs(data)
        setLogsError(null)

        if (data.length > 0) {
          setSelectedLogId(data[0].id)
          setSelectedLog(null)
          setIsLoadingDetail(true)
          setDetailError(null)
        }
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        setLogsError(getErrorMessage(error, 'Could not load admin logs.'))
      })
      .finally(() => {
        if (cancelled) {
          return
        }

        setIsLoadingLogs(false)
      })

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    let cancelled = false

    listAdminFeedback()
      .then((data) => {
        if (cancelled) {
          return
        }

        setFeedback(data)
        setFeedbackError(null)
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        setFeedbackError(getErrorMessage(error, 'Could not load feedback.'))
      })
      .finally(() => {
        if (cancelled) {
          return
        }

        setIsLoadingFeedback(false)
      })

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!selectedLogId) {
      return
    }

    let cancelled = false

    getAdminLog(selectedLogId)
      .then((detail) => {
        if (cancelled) {
          return
        }

        setSelectedLog(detail)
        setDetailError(null)
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }

        setDetailError(getErrorMessage(error, 'Could not load log detail.'))
      })
      .finally(() => {
        if (cancelled) {
          return
        }

        setIsLoadingDetail(false)
      })

    return () => {
      cancelled = true
    }
  }, [selectedLogId])

  async function refreshAll() {
    setIsLoadingLogs(true)
    setIsLoadingFeedback(true)
    setLogsError(null)
    setFeedbackError(null)
    setDetailError(null)

    try {
      const [logsData, feedbackData] = await Promise.all([
        listAdminLogs(),
        listAdminFeedback(),
      ])

      setLogs(logsData)
      setFeedback(feedbackData)

      if (logsData.length === 0) {
        setSelectedLogId(null)
        setSelectedLog(null)
        setIsLoadingDetail(false)
        return
      }

      const nextSelectedLogId =
        selectedLogId && logsData.some((log) => log.id === selectedLogId)
          ? selectedLogId
          : logsData[0].id

      setSelectedLogId(nextSelectedLogId)
      setSelectedLog(null)
      setIsLoadingDetail(true)
    } catch (error) {
      setLogsError(getErrorMessage(error, 'Could not refresh admin logs.'))
    } finally {
      setIsLoadingLogs(false)
      setIsLoadingFeedback(false)
    }
  }

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="Admin monitoring"
        title="Admin Logs"
        description="Review saved chat questions, generated answers, retrieved sources, and employee feedback."
        actions={
          <button
            className="secondary-button"
            type="button"
            onClick={() => {
              void refreshAll()
            }}
          >
            Refresh
          </button>
        }
      />

      {(logsError || feedbackError) && (
        <div className="page-stack">
          {logsError && <ErrorMessage message={logsError} />}
          {feedbackError && <ErrorMessage message={feedbackError} />}
        </div>
      )}

      <section className="admin-logs-grid">
        <div className="card">
          <div className="table-header">
            <div>
              <p className="eyebrow">Question logs</p>
              <h2>Saved conversations</h2>
              <p className="muted">
                {logs.length} log{logs.length === 1 ? '' : 's'} available
              </p>
            </div>
          </div>

          {isLoadingLogs && <LoadingState message="Loading question logs..." />}

          {!isLoadingLogs && !logsError && logs.length === 0 && (
            <EmptyState
              title="No question logs"
              message="Ask a question in the chat page to create the first log."
            />
          )}

          {!isLoadingLogs && !logsError && logs.length > 0 && (
            <div className="logs-list">
              {logs.map((log) => {
                const isSelected = selectedLogId === log.id

                return (
                  <button
                    className={`log-list-item ${isSelected ? 'selected' : ''}`}
                    key={log.id}
                    type="button"
                    onClick={() => selectLog(log.id)}
                  >
                    <span className="log-question">{log.question}</span>

                    <span className="log-preview">
                      {log.answer_preview || 'No answer preview'}
                    </span>

                    <span className="log-meta-row">
                      <span>{formatDateTime(log.created_at)}</span>
                      <span>{log.sources_count} sources</span>
                      <span>{log.feedback_count} feedback</span>
                    </span>
                  </button>
                )
              })}
            </div>
          )}
        </div>

        <div className="card">
          <div className="table-header">
            <div>
              <p className="eyebrow">Selected log</p>
              <h2>Log detail</h2>
            </div>
          </div>

          {detailError && <ErrorMessage message={detailError} />}

          {isLoadingDetail && <LoadingState message="Loading log detail..." />}

          {!isLoadingDetail && !selectedLog && (
            <EmptyState
              title="No log selected"
              message="Select a question log from the list to inspect it."
            />
          )}

          {!isLoadingDetail && selectedLog && (
            <div className="log-detail">
              <div className="log-detail-block">
                <p className="eyebrow">Question</p>
                <h3>{selectedLog.question}</h3>
                <p className="muted">
                  Created: {formatDateTime(selectedLog.created_at)}
                </p>
              </div>

              <div className="log-detail-stats">
                <span>{selectedLog.sources_count} sources</span>
                <span>{selectedLog.feedback_count} feedback</span>
                <span>User: {selectedLog.user_id ?? 'unknown'}</span>
              </div>

              <div className="log-detail-block">
                <p className="eyebrow">Answer</p>
                <AnswerText text={selectedLog.answer} compact />
              </div>

              <div className="log-detail-block">
                <p className="eyebrow">Used sources JSON</p>
                <UsedSourcesPanel value={selectedLog.used_sources ?? []} />
              </div>

              <div className="log-detail-block">
                <p className="eyebrow">Feedback for this log</p>

                {isLoadingFeedback && <LoadingState message="Loading feedback..." />}

                {!isLoadingFeedback && selectedLogFeedback.length === 0 && (
                  <EmptyState
                    title="No feedback for this log"
                    message="Employees have not rated this answer yet."
                  />
                )}

                {!isLoadingFeedback && selectedLogFeedback.length > 0 && (
                  <div className="feedback-list">
                    {selectedLogFeedback.map((item) => (
                      <FeedbackItemCard item={item} key={item.id} />
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </section>

      <section className="card">
        <div className="table-header">
          <div>
            <p className="eyebrow">All feedback</p>
            <h2>Feedback registry</h2>
            <p className="muted">
              Admin overview of all answer ratings submitted by employees.
            </p>
          </div>
        </div>

        {isLoadingFeedback && <LoadingState message="Loading feedback..." />}

        {!isLoadingFeedback && !feedbackError && feedback.length === 0 && (
          <EmptyState
            title="No feedback"
            message="Feedback will appear here after users rate answers."
          />
        )}

        {!isLoadingFeedback && !feedbackError && feedback.length > 0 && (
          <div className="feedback-table">
            {feedback.map((item) => (
              <article className="feedback-table-row" key={item.id}>
                <strong>{item.rating}/5</strong>
                <span>{item.comment || 'No comment'}</span>
                <span>{formatDateTime(item.created_at)}</span>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}