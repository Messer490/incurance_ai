import { apiRequest } from './client'
import type { LoginRequest, LoginResponse, User } from '../types/auth'

export function login(payload: LoginRequest): Promise<LoginResponse> {
  return apiRequest<LoginResponse>('/auth/login', {
    method: 'POST',
    body: payload,
  })
}

export function getMe(token?: string | null): Promise<User> {
  return apiRequest<User>('/auth/me', {
    token,
  })
}