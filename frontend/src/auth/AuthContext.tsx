import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

import { getMe, login as loginRequest } from '../api/authApi'
import { clearStoredToken, getStoredToken, setStoredToken } from '../api/client'
import type { User } from '../types/auth'
import { AuthContext, type AuthContextValue } from './AuthContextCore'

const USER_STORAGE_KEY = 'insurance_ai_user'

function getStoredUser(): User | null {
  const rawUser = localStorage.getItem(USER_STORAGE_KEY)

  if (!rawUser) {
    return null
  }

  try {
    return JSON.parse(rawUser) as User
  } catch {
    localStorage.removeItem(USER_STORAGE_KEY)
    return null
  }
}

function setStoredUser(user: User): void {
  localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user))
}

function clearStoredUser(): void {
  localStorage.removeItem(USER_STORAGE_KEY)
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getStoredToken())
  const [user, setUser] = useState<User | null>(() => getStoredUser())
  const [isLoading, setIsLoading] = useState<boolean>(() => Boolean(getStoredToken()))

  const clearAuthState = useCallback(() => {
    clearStoredToken()
    clearStoredUser()
    setToken(null)
    setUser(null)
  }, [])

  const logout = useCallback(() => {
    clearAuthState()
    setIsLoading(false)
  }, [clearAuthState])

  useEffect(() => {
    const currentToken = getStoredToken()

    if (!currentToken) {
      return
    }

    let cancelled = false

    getMe(currentToken)
      .then((currentUser) => {
        if (cancelled) {
          return
        }

        setStoredUser(currentUser)
        setToken(currentToken)
        setUser(currentUser)
      })
      .catch(() => {
        if (cancelled) {
          return
        }

        clearStoredToken()
        clearStoredUser()
        setToken(null)
        setUser(null)
      })
      .finally(() => {
        if (cancelled) {
          return
        }

        setIsLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [])

  const refreshCurrentUser = useCallback(async () => {
    const currentToken = getStoredToken()

    if (!currentToken) {
      clearAuthState()
      setIsLoading(false)
      return
    }

    setIsLoading(true)

    try {
      const currentUser = await getMe(currentToken)
      setStoredUser(currentUser)
      setToken(currentToken)
      setUser(currentUser)
    } catch {
      clearAuthState()
    } finally {
      setIsLoading(false)
    }
  }, [clearAuthState])

  const login = useCallback(async (email: string, password: string) => {
    const response = await loginRequest({ email, password })

    setStoredToken(response.access_token)
    setStoredUser(response.user)

    setToken(response.access_token)
    setUser(response.user)
    setIsLoading(false)
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(token && user),
      isLoading,
      login,
      logout,
      refreshCurrentUser,
    }),
    [user, token, isLoading, login, logout, refreshCurrentUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}