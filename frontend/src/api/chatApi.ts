import { apiRequest } from './client'
import type { ChatAskRequest, ChatAskResponse } from '../types/chat'

export function askQuestion(payload: ChatAskRequest): Promise<ChatAskResponse> {
  return apiRequest<ChatAskResponse>('/chat/ask', {
    method: 'POST',
    body: payload,
  })
}