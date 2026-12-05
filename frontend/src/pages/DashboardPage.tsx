import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { FilePlus, MessageCircle } from 'lucide-react'
import { getDashboard } from '../api/client'
import type { Dashboard } from '../api/types'
import DeadlineRing from '../components/DeadlineRing'
import FolderStack from '../components/FolderStack'
import StatusOverview from '../components/StatusOverview'
import { useAuth } from '../auth/context'

export default function DashboardPage() {
  const { user } = useAuth()
  const [dashboard, setDashboard] = useState<Dashboard | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false

    getDashboard()
      .then((data) => {
        if (!ignore) setDashboard(data)
      })
      .catch(() => {
        if (!ignore) setError('Das Dashboard konnte nicht geladen werden.')
      })

    return () => {
      ignore = true
    }
  }, [])

  const today = new Intl.DateTimeFormat('de-DE', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  }).format(new Date())

  return (
    <div className="page dashboard-page">
      <div className="dashboard-greeting">
        <p className="muted">{today}</p>
        <h1 className="page-title">Hallo {user?.name}</h1>
      </div>

      {error && <p role="alert" className="error-message dashboard-full">{error}</p>}
      {!error && !dashboard && <p className="muted dashboard-full">Wird geladen …</p>}

      {dashboard && (
        <>
          <h2 className="section-title dashboard-overview-title">Überblick</h2>
          <DeadlineRing cases={dashboard.open_cases} />
          <StatusOverview dashboard={dashboard} />
          {/* open_cases is already sorted: missed deadlines first, then the soonest */}
          <FolderStack cases={dashboard.open_cases} />
          <Link to="/cases" className="inline-link all-cases-link">
            Alle Vorgänge ansehen →
          </Link>
        </>
      )}

      <div className="action-row">
        <Link to="/letters/new" className="button button-primary">
          <FilePlus size={18} aria-hidden="true" /> Brief hinzufügen
        </Link>
        <Link to="/chat" className="button">
          <MessageCircle size={18} aria-hidden="true" /> Post-Assistent
        </Link>
      </div>
    </div>
  )
}