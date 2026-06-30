export interface AdminQuestionLogListItem {
  id: string
  user_id: string | null
  question: string
  answer_preview: string | null
  sources_count: number
  feedback_count: number
  created_at: string
}

export interface AdminQuestionLogDetail {
  id: string
  user_id: string | null
  question: string
  answer: string | null
  used_sources: unknown[] | null
  sources_count: number
  feedback_count: number
  created_at: string
}

export interface AdminFeedbackItem {
  id: string
  question_log_id: string
  user_id: string | null
  rating: number
  comment: string | null
  created_at: string
}