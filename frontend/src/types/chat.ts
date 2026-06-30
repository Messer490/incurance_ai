export interface ChatAskRequest {
  question: string
  limit: number
}

export interface ChatSource {
  document_id: string
  document_title: string
  chunk_id: string
  article_number: string | null
  article_title: string | null
  chapter_title: string | null
  preview: string
  final_score: number
  chat_rank_score: number
  rank_position: number
  matched_by: string[]
}

export interface ChatAskResponse {
  question_log_id: string
  question: string
  answer: string
  sources: ChatSource[]
  retrieval_results_count: number
}