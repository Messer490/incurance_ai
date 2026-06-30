import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { LoginPage } from './LoginPage'

const loginMock = vi.fn()

vi.mock('../auth/useAuth', () => ({
  useAuth: () => ({
    isAuthenticated: false,
    login: loginMock,
  }),
}))

function renderLoginPage() {
  return render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>,
  )
}

describe('LoginPage', () => {
  beforeEach(() => {
    loginMock.mockReset()
  })

  it('renders login form and demo account buttons', () => {
    renderLoginPage()

    expect(
      screen.getByRole('heading', { name: /insurance ai assistant/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument()

    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /use admin/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /use employee/i })).toBeInTheDocument()
  })

  it('fills employee account by default', () => {
    renderLoginPage()

    expect(screen.getByLabelText(/email/i)).toHaveValue('employee@example.com')
    expect(screen.getByLabelText(/password/i)).toHaveValue('employee123')
  })

  it('switches to admin demo account', async () => {
    const user = userEvent.setup()
    renderLoginPage()

    await user.click(screen.getByRole('button', { name: /use admin/i }))

    expect(screen.getByLabelText(/email/i)).toHaveValue('admin@example.com')
    expect(screen.getByLabelText(/password/i)).toHaveValue('admin123')
  })

  it('submits credentials through login function', async () => {
    const user = userEvent.setup()
    loginMock.mockResolvedValueOnce(undefined)

    renderLoginPage()

    await user.click(screen.getByRole('button', { name: /use admin/i }))
    await user.click(screen.getByRole('button', { name: /sign in/i }))

    expect(loginMock).toHaveBeenCalledWith('admin@example.com', 'admin123')
  })

  it('shows fallback error when login fails unexpectedly', async () => {
    const user = userEvent.setup()
    loginMock.mockRejectedValueOnce(new Error('network failed'))

    renderLoginPage()

    await user.click(screen.getByRole('button', { name: /sign in/i }))

    expect(
      await screen.findByText(/could not login\. please try again\./i),
    ).toBeInTheDocument()
  })
})