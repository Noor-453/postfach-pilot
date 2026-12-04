import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { LogIn, Mail, UserPlus } from 'lucide-react'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/context'

type Mode = 'login' | 'register'

const MIN_PASSWORD_LENGTH = 8

/** Turn a backend error into a message the user understands. */
function errorMessage(error: unknown, mode: Mode): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return 'E-Mail oder Passwort ist falsch.'
    if (error.status === 409) return 'Für diese E-Mail gibt es schon ein Konto. Bitte melde dich an.'
    if (error.status === 422) {
      return 'Bitte gib eine gültige E-Mail und ein Passwort mit mindestens 8 Zeichen ein.'
    }
  }
  return mode === 'login'
    ? 'Die Anmeldung hat nicht geklappt. Bitte versuche es noch einmal.'
    : 'Die Registrierung hat nicht geklappt. Bitte versuche es noch einmal.'
}

export default function LoginPage() {
  const { user, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from ?? '/'

  const [mode, setMode] = useState<Mode>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  // Already logged in (e.g. opened /login by hand): go straight to the app
  if (user) {
    return <Navigate to={from} replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    if (mode === 'register' && password.length < MIN_PASSWORD_LENGTH) {
      setError('Das Passwort muss mindestens 8 Zeichen lang sein.')
      return
    }

    setBusy(true)
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register(email, name, password)
      }
      navigate(from, { replace: true })
    } catch (caught) {
      setError(errorMessage(caught, mode))
    } finally {
      setBusy(false)
    }
  }

  function switchMode(next: Mode) {
    setMode(next)
    setError(null)
  }

  const isLogin = mode === 'login'

  return (
    <div className="auth-shell">
      <div className="auth-brand">
        <Mail size={22} aria-hidden="true" />
        <span>Postfach Pilot</span>
      </div>

      <form className="card auth-card" onSubmit={(event) => void handleSubmit(event)}>
        <h1 className="page-title">{isLogin ? 'Anmelden' : 'Konto erstellen'}</h1>
        <p className="muted">
          {isLogin
            ? 'Melde dich an, um deine Briefe und Vorgänge zu sehen.'
            : 'Deine Briefe sind nur für dich sichtbar.'}
        </p>

        {error && <p role="alert" className="error-message">{error}</p>}

        {!isLogin && (
          <label className="field">
            Name
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              autoComplete="name"
              maxLength={100}
              required
            />
          </label>
        )}

        <label className="field">
          E-Mail
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
            required
          />
        </label>

        <label className="field">
          Passwort
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete={isLogin ? 'current-password' : 'new-password'}
            minLength={isLogin ? undefined : MIN_PASSWORD_LENGTH}
            maxLength={128}
            required
          />
        </label>

        <button type="submit" className="button button-primary" disabled={busy}>
          {isLogin ? <LogIn size={18} aria-hidden="true" /> : <UserPlus size={18} aria-hidden="true" />}
          {busy ? 'Bitte warten …' : isLogin ? 'Anmelden' : 'Registrieren'}
        </button>

        <p className="muted auth-switch">
          {isLogin ? 'Noch kein Konto?' : 'Schon ein Konto?'}{' '}
          <button
            type="button"
            className="text-action"
            onClick={() => switchMode(isLogin ? 'register' : 'login')}
          >
            {isLogin ? 'Registrieren' : 'Anmelden'}
          </button>
        </p>
      </form>
    </div>
  )
}