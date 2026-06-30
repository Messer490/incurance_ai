export interface FeedbackCreateRequest {
  question_log_id: string
  rating: number
  comment: string | null
}

export interface FeedbackResponse {
  id: string
  question_log_id: string
  user_id: string | null
  rating: number
  comment: string | null
  created_at: string
}