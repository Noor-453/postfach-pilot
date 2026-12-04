import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { FilePlus, MessageCircle } from 'lucide-react'
import { getDashboard } from '../api/client'
import type { Dashboard } from '../api/types'
import CaseCard from '../components/CaseCard'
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
    <div className="page">
      <div>
        <p className="muted">{today}</p>
        <h1 className="page-title">Hallo {user?.name}</h1>
      </div>

      {error && <p role="alert" className="error-message">{error}</p>}
      {!error && !dashboard && <p className="muted">Wird geladen …</p>}

      {dashboard && (
        <>
          <StatusOverview dashboard={dashboard} />

          <section className="case-section">
            <h2 className="section-title">Offene Vorgänge ({dashboard.open_cases.length})</h2>
            {dashboard.open_cases.length === 0 ? (
              <p className="muted">Keine offenen Vorgänge.</p>
            ) : (
              dashboard.open_cases.map((caseItem) => (
                <CaseCard key={caseItem.id} caseItem={caseItem} />
              ))
            )}
          </section>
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