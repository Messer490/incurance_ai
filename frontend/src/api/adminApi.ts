import { apiRequest } from './client'
import type {
  AdminFeedbackItem,
  AdminQuestionLogDetail,
  AdminQuestionLogListItem,
} from '../types/admin'

export function listAdminLogs(): Promise<AdminQuestionLogListItem[]> {
  return apiRequest<AdminQuestionLogListItem[]>('/admin/logs')
}

export function getAdminLog(logId: string): Promise<AdminQuestionLogDetail> {
  return apiRequest<AdminQuestionLogDetail>(`/admin/logs/${logId}`)
}

export function listAdminFeedback(): Promise<AdminFeedbackItem[]> {
  return apiRequest<AdminFeedbackItem[]>('/admin/feedback')
}