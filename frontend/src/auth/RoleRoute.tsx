import type { ReactNode } from 'react'

import { useAuth } from './useAuth'
import type { UserRole } from '../types/auth'

type RoleRouteProps = {
  allowedRoles: UserRole[]
  children: ReactNode
}

export function RoleRoute({ allowedRoles, children }: RoleRouteProps) {
  const { user } = useAuth()

  if (!user || !allowedRoles.includes(user.role)) {
    return (
      <main className="page-shell">
        <section className="card">
          <p className="eyebrow">403</p>
          <h1>Access denied</h1>
          <p className="muted">
            You do not have permission to open this page.
          </p>
        </section>
      </main>
    )
  }

  return children
}