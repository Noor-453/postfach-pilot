import { createContext, useContext } from 'react'
import type { User } from '../api/types'

export interface AuthState {
  /** The logged-in user, or null when nobody is logged in. */
  user: User | null
  /** True while the app checks a stored token at startup. */
  loading: boolean
  /** True after "Abmelden" was clicked (not after an expired login). */
  loggedOutOnPurpose: boolean
  login: (email: string, password: string) => Promise<void>
  register: (email: string, name: string, password: string) => Promise<void>
  logout: () => void
  /** Show changed profile data (e.g. a new name) everywhere at once. */
  updateUser: (user: User) => void
}

// A context is shared state that every component below the provider can read,
// without passing it through props (like a global store, but scoped to the app).
export const AuthContext = createContext<AuthState | null>(null)

/** Read the login state in any component: const { user, logout } = useAuth() */
export function useAuth(): AuthState {
  const auth = useContext(AuthContext)
  if (!auth) {
    throw new Error('useAuth must be used inside <AuthProvider>')
  }
  return auth
}