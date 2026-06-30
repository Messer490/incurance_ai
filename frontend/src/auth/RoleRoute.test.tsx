import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { RoleRoute } from './RoleRoute'

const useAuthMock = vi.hoisted(() => vi.fn())

vi.mock('./useAuth', () => ({
  useAuth: useAuthMock,
}))

describe('RoleRoute', () => {
  beforeEach(() => {
    useAuthMock.mockReset()
  })

  it('renders children when user role is allowed', () => {
    useAuthMock.mockReturnValue({
      user: {
        id: 'admin-1',
        email: 'admin@example.com',
        full_name: 'Admin User',
        role: 'admin',
        is_active: true,
      },
    })

    render(
      <RoleRoute allowedRoles={['admin']}>
        <h1>Admin content</h1>
      </RoleRoute>,
    )

    expect(
      screen.getByRole('heading', { name: /admin content/i }),
    ).toBeInTheDocument()
  })

  it('shows access denied when user role is not allowed', () => {
    useAuthMock.mockReturnValue({
      user: {
        id: 'employee-1',
        email: 'employee@example.com',
        full_name: 'Employee User',
        role: 'employee',
        is_active: true,
      },
    })

    render(
      <RoleRoute allowedRoles={['admin']}>
        <h1>Admin content</h1>
      </RoleRoute>,
    )

    expect(
      screen.getByRole('heading', { name: /access denied/i }),
    ).toBeInTheDocument()

    expect(
      screen.queryByRole('heading', { name: /admin content/i }),
    ).not.toBeInTheDocument()
  })

  it('shows access denied when user is missing', () => {
    useAuthMock.mockReturnValue({
      user: null,
    })

    render(
      <RoleRoute allowedRoles={['admin']}>
        <h1>Admin content</h1>
      </RoleRoute>,
    )

    expect(
      screen.getByRole('heading', { name: /access denied/i }),
    ).toBeInTheDocument()
  })
})