import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ProtectedRoute } from './ProtectedRoute'

const useAuthMock = vi.hoisted(() => vi.fn())

vi.mock('./useAuth', () => ({
  useAuth: useAuthMock,
}))

function renderProtectedRoute(initialPath = '/private') {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route
          path="/private"
          element={
            <ProtectedRoute>
              <h1>Private content</h1>
            </ProtectedRoute>
          }
        />
        <Route path="/login" element={<h1>Login page</h1>} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('ProtectedRoute', () => {
  beforeEach(() => {
    useAuthMock.mockReset()
  })

  it('shows loading state while session is being checked', () => {
    useAuthMock.mockReturnValue({
      isAuthenticated: false,
      isLoading: true,
      user: null,
    })

    renderProtectedRoute()

    expect(screen.getByText(/checking session/i)).toBeInTheDocument()
  })

  it('redirects unauthenticated users to login page', () => {
    useAuthMock.mockReturnValue({
      isAuthenticated: false,
      isLoading: false,
      user: null,
    })

    renderProtectedRoute()

    expect(
      screen.getByRole('heading', { name: /login page/i }),
    ).toBeInTheDocument()

    expect(
      screen.queryByRole('heading', { name: /private content/i }),
    ).not.toBeInTheDocument()
  })

  it('renders children for authenticated users', () => {
    useAuthMock.mockReturnValue({
      isAuthenticated: true,
      isLoading: false,
      user: {
        id: 'user-1',
        email: 'employee@example.com',
        full_name: 'Employee User',
        role: 'employee',
        is_active: true,
      },
    })

    renderProtectedRoute()

    expect(
      screen.getByRole('heading', { name: /private content/i }),
    ).toBeInTheDocument()
  })
})
