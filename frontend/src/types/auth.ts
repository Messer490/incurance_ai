export type UserRole = 'employee' | 'admin'

export interface User {
  id: string
  email: string
  full_name: string | null
  role: UserRole
  is_active: boolean
}

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: 'bearer'
  user: User
}