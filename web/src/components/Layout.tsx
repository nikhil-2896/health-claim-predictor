import { Link, NavLink, Outlet, useMatch } from 'react-router-dom'
import { useAuth } from '../auth/auth'
import { LogOutIcon, ShieldIcon } from './Icons'

export function Layout() {
  const { email, logout } = useAuth()
  const reviewMatch = useMatch('/policies/:id/review')
  const estimateMatch = useMatch('/policies/:id/estimate')
  const policyId = reviewMatch?.params.id ?? estimateMatch?.params.id

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="topbar-left">
            <Link to="/" className="brand">
              <span className="brand-mark">
                <ShieldIcon size={17} />
              </span>
              <span>Claim Predictor</span>
            </Link>

            <nav className="nav-links" aria-label="Primary">
              <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'is-active' : ''}`}>
                Policies
              </NavLink>
              {policyId && (
                <>
                  <span className="nav-sep" aria-hidden="true">
                    /
                  </span>
                  <NavLink
                    to={`/policies/${policyId}/review`}
                    className={({ isActive }) => `nav-link ${isActive ? 'is-active' : ''}`}
                  >
                    Review rules
                  </NavLink>
                  <NavLink
                    to={`/policies/${policyId}/estimate`}
                    className={({ isActive }) => `nav-link ${isActive ? 'is-active' : ''}`}
                  >
                    Estimate claim
                  </NavLink>
                </>
              )}
            </nav>
          </div>

          <div className="topbar-right">
            {email && <span className="user-pill" title={email}>{email}</span>}
            <button type="button" className="btn btn-ghost btn-sm" onClick={logout}>
              <LogOutIcon size={15} />
              <span>Log out</span>
            </button>
          </div>
        </div>
      </header>

      <main className="container">
        <Outlet />
      </main>
    </div>
  )
}
