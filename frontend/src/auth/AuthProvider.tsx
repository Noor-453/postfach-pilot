import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import * as api from '../api/client'
import type { TokenResponse, User } from '../api/types'
import { AuthContext } from './context'

/** Keeps track of who is logged in and offers login, register and logout. */
export default function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  // True after clicking "Abmelden": the next login then starts at "/"
  const [loggedOutOnPurpose, setLoggedOutOnPurpose] = useState(false)
  // Only "loading" if there is a stored token to check
  const [loading, setLoading] = useState(() => api.getToken() !== null)

  // At startup: is the stored token still valid? Then load the user's name.
  useEffect(() => {
    if (!api.getToken()) return
    let ignore = false

    api
      .getMe()
      .then((me) => {
        if (!ignore) setUser(me)
      })
      .catch(() => {
        // Token expired or invalid: start logged out
        api.clearToken()
      })
      .finally(() => {
        if (!ignore) setLoading(false)
      })

    return () => {
      ignore = true
    }
  }, [])

  // The backend rejected the token during use (client.ts fires this event)
  useEffect(() => {
    const onLoggedOut = () => setUser(null)
    window.addEventListener(api.LOGGED_OUT_EVENT, onLoggedOut)
    return () => window.removeEventListener(api.LOGGED_OUT_EVENT, onLoggedOut)
  }, [])

  const acceptToken = useCallback((answer: TokenResponse) => {
    api.saveToken(answer.access_token)
    setLoggedOutOnPurpose(false)
    setUser(answer.user)
  }, [])

  const login = useCallback(
    async (email: string, password: string) => acceptToken(await api.login(email, password)),
    [acceptToken],
  )

  const register = useCallback(
    async (email: string, name: string, password: string) =>
      acceptToken(await api.register(email, name, password)),
    [acceptToken],
  )

  // Logging out on purpose: the login page gets no page to come back to, so
  // the next login (maybe another account) starts at "/". An expired token
  // (event above) keeps the page, so the user can continue where she was.
  const logout = useCallback(() => {
    api.clearToken()
    setLoggedOutOnPurpose(true)
    setUser(null)
  }, [])

  const updateUser = useCallback((changed: User) => setUser(changed), [])

  const value = useMemo(
    () => ({ user, loading, loggedOutOnPurpose, login, register, logout, updateUser }),
    [user, loading, loggedOutOnPurpose, login, register, logout, updateUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}