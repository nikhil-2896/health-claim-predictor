import { Link, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/auth'

export function Layout() {
  const { email, logout } = useAuth()

  return (
    <div className="app-shell">
      <header className="header">
        <Link to="/" className="brand">
          Claim Predictor
        </Link>
        <div className="header-right">
          <span className="muted">{email}</span>
          <button type="button" className="btn" onClick={logout}>
            Log out
          </button>
        </div>
      </header>
      <main className="container">
        <Outlet />
      </main>
    </div>
  )
}