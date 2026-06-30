import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'

import { ApiError } from '../api/client'
import { useAuth } from '../auth/useAuth'
import { ErrorMessage } from '../components/common/ErrorMessage'

type DemoAccount = {
  label: string
  email: string
  password: string
}

const DEMO_ACCOUNTS: DemoAccount[] = [
  {
    label: 'Admin',
    email: 'admin@example.com',
    password: 'admin123',
  },
  {
    label: 'Employee',
    email: 'employee@example.com',
    password: 'employee123',
  },
]

export function LoginPage() {
  const { isAuthenticated, login } = useAuth()
  const navigate = useNavigate()

  const [email, setEmail] = useState('employee@example.com')
  const [password, setPassword] = useState('employee123')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  if (isAuthenticated) {
    return <Navigate to="/chat" replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setIsSubmitting(true)

    try {
      await login(email.trim(), password)
      navigate('/chat', { replace: true })
    } catch (error) {
      if (error instanceof ApiError) {
        setError(error.message)
      } else {
        setError('Could not login. Please try again.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  function fillDemoAccount(account: DemoAccount) {
    setEmail(account.email)
    setPassword(account.password)
    setError(null)
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-header">
          <p className="eyebrow">Internal legal assistant</p>
          <h1>Insurance AI Assistant</h1>
          <p className="muted">
            Sign in with a development account to test the frontend foundation.
          </p>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <label>
            Email
            <input
              autoComplete="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>

          <label>
            Password
            <input
              autoComplete="current-password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>

          {error && <ErrorMessage message={error} />}

          <button className="primary-button" disabled={isSubmitting} type="submit">
            {isSubmitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <div className="demo-accounts">
          <p className="muted">Demo accounts</p>
          <div className="demo-buttons">
            {DEMO_ACCOUNTS.map((account) => (
              <button
                key={account.email}
                className="secondary-button"
                type="button"
                onClick={() => fillDemoAccount(account)}
              >
                Use {account.label}
              </button>
            ))}
          </div>
        </div>
      </section>
    </main>
  )
}