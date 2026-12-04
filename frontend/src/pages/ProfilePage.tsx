import { useState } from 'react'
import type { FormEvent } from 'react'
import { KeyRound, LogOut, Trash2, UserRound } from 'lucide-react'
import { ApiError, changePassword, deleteAccount, updateMe } from '../api/client'
import { useAuth } from '../auth/context'

const MIN_PASSWORD_LENGTH = 8

/** A short success or error message under a form. */
interface Feedback {
  kind: 'success' | 'error'
  text: string
}

function FeedbackMessage({ feedback }: { feedback: Feedback | null }) {
  if (!feedback) return null
  return (
    <p role={feedback.kind === 'error' ? 'alert' : 'status'} className={`profile-feedback profile-${feedback.kind}`}>
      {feedback.text}
    </p>
  )
}

/** "Wrong password" (400) needs its own message; everything else is a general error. */
function passwordError(error: unknown): string {
  if (error instanceof ApiError && error.status === 400) return 'Das Passwort ist falsch.'
  if (error instanceof ApiError && error.status === 422) {
    return 'Das neue Passwort muss mindestens 8 Zeichen lang sein.'
  }
  return 'Das hat gerade nicht geklappt. Bitte versuche es noch einmal.'
}

export default function ProfilePage() {
  const { user, logout, updateUser } = useAuth()

  // Name
  const [name, setName] = useState(user?.name ?? '')
  const [nameFeedback, setNameFeedback] = useState<Feedback | null>(null)

  // Password
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [passwordFeedback, setPasswordFeedback] = useState<Feedback | null>(null)

  // Delete account
  const [deletePassword, setDeletePassword] = useState('')
  const [deleteFeedback, setDeleteFeedback] = useState<Feedback | null>(null)

  const [busy, setBusy] = useState(false)

  if (!user) return null

  async function saveName(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setNameFeedback(null)
    try {
      const changed = await updateMe(name)
      updateUser(changed)
      setName(changed.name)
      setNameFeedback({ kind: 'success', text: 'Name gespeichert.' })
    } catch {
      setNameFeedback({ kind: 'error', text: 'Der Name konnte nicht gespeichert werden.' })
    } finally {
      setBusy(false)
    }
  }

  async function savePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setPasswordFeedback(null)
    if (newPassword.length < MIN_PASSWORD_LENGTH) {
      setPasswordFeedback({ kind: 'error', text: 'Das neue Passwort muss mindestens 8 Zeichen lang sein.' })
      return
    }
    setBusy(true)
    try {
      await changePassword(currentPassword, newPassword)
      setCurrentPassword('')
      setNewPassword('')
      setPasswordFeedback({ kind: 'success', text: 'Passwort geändert.' })
    } catch (error) {
      setPasswordFeedback({ kind: 'error', text: passwordError(error) })
    } finally {
      setBusy(false)
    }
  }

  async function removeAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setDeleteFeedback(null)
    const sure = window.confirm(
      'Konto wirklich löschen? Alle Vorgänge, Briefe und Dateien werden endgültig gelöscht. Das kann nicht rückgängig gemacht werden.',
    )
    if (!sure) return

    setBusy(true)
    try {
      await deleteAccount(deletePassword)
      logout() // the token belongs to a deleted account now
    } catch (error) {
      setDeleteFeedback({ kind: 'error', text: passwordError(error) })
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <div className="profile-head">
        <span className="profile-avatar" aria-hidden="true">
          {user.name.trim().charAt(0).toUpperCase() || <UserRound size={28} />}
        </span>
        <div>
          <h1 className="page-title">{user.name}</h1>
          <p className="muted">{user.email}</p>
        </div>
      </div>

      <form className="card form-fields" onSubmit={(event) => void saveName(event)}>
        <h2 className="card-title">Name</h2>
        <label className="field">
          So begrüßt dich die App
          <input value={name} onChange={(event) => setName(event.target.value)} maxLength={100} required />
        </label>
        <button type="submit" className="button" disabled={busy || name.trim() === user.name}>
          Name speichern
        </button>
        <FeedbackMessage feedback={nameFeedback} />
      </form>

      <form className="card form-fields" onSubmit={(event) => void savePassword(event)}>
        <h2 className="card-title">
          <KeyRound size={16} aria-hidden="true" className="notice-icon" /> Passwort ändern
        </h2>
        <label className="field">
          Aktuelles Passwort
          <input
            type="password"
            value={currentPassword}
            onChange={(event) => setCurrentPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        <label className="field">
          Neues Passwort (mindestens 8 Zeichen)
          <input
            type="password"
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            autoComplete="new-password"
            minLength={MIN_PASSWORD_LENGTH}
            maxLength={128}
            required
          />
        </label>
        <button type="submit" className="button" disabled={busy}>
          Passwort ändern
        </button>
        <FeedbackMessage feedback={passwordFeedback} />
      </form>

      <button type="button" className="button" onClick={logout}>
        <LogOut size={18} aria-hidden="true" /> Abmelden
      </button>

      <form className="card form-fields danger-zone" onSubmit={(event) => void removeAccount(event)}>
        <h2 className="card-title">
          <Trash2 size={16} aria-hidden="true" className="notice-icon" /> Konto löschen
        </h2>
        <p className="muted">
          Löscht dein Konto mit allen Vorgängen, Briefen und hochgeladenen Dateien. Das kann nicht rückgängig gemacht werden.
        </p>
        <label className="field">
          Zur Bestätigung: dein Passwort
          <input
            type="password"
            value={deletePassword}
            onChange={(event) => setDeletePassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        <button type="submit" className="button button-danger" disabled={busy}>
          Konto endgültig löschen
        </button>
        <FeedbackMessage feedback={deleteFeedback} />
      </form>
    </div>
  )
}