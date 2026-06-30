import { NavLink, useNavigate } from 'react-router-dom'

import { useAuth } from '../../auth/useAuth'

export function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="navbar">
      <div className="navbar-brand">
        <span className="brand-mark">IA</span>
        <div>
          <strong>Insurance AI Assistant</strong>
          <span>Legal RAG backend MVP</span>
        </div>
      </div>

      <nav className="navbar-links">
        <NavLink to="/chat">Chat</NavLink>
        <NavLink to="/documents">Documents</NavLink>

        {user?.role === 'admin' && (
          <>
            <NavLink to="/admin/documents">Admin Documents</NavLink>
            <NavLink to="/admin/logs">Admin Logs</NavLink>
          </>
        )}
      </nav>

      <div className="navbar-user">
        <div className="user-meta">
          <span>{user?.email}</span>
          <span className={`role-badge role-${user?.role}`}>{user?.role}</span>
        </div>
        <button className="secondary-button" type="button" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </header>
  )
}