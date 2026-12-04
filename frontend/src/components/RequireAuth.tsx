import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '../auth/context'

/** Shows the page only when logged in; otherwise sends the user to /login. */
export default function RequireAuth() {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return <p className="muted auth-loading">Wird geladen …</p>
  }

  if (!user) {
    // Remember where the user wanted to go, to come back after the login
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  return <Outlet />
}