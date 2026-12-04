import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../auth/context'

/** Shows the page only when logged in; otherwise sends the user to /login. */
export default function RequireAuth() {
  const { user, loading, loggedOutOnPurpose } = useAuth()
  const location = useLocation()

  if (loading) {
    return <p className="muted auth-loading">Wird geladen …</p>
  }

  if (!user) {
    // Remember where the user wanted to go, to come back after the login,
    // but not after "Abmelden": then the next login starts at the start page
    const state = loggedOutOnPurpose ? undefined : { from: location.pathname }
    return <Navigate to="/login" replace state={state} />
  }

  return <Outlet />
}