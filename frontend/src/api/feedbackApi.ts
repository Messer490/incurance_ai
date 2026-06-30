import { apiRequest } from './client'
import type { FeedbackCreateRequest, FeedbackResponse } from '../types/feedback'

export function submitFeedback(payload: FeedbackCreateRequest): Promise<FeedbackResponse> {
  return apiRequest<FeedbackResponse>('/feedback', {
    method: 'POST',
    body: payload,
  })
}