import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getCases } from '../api/client'
import type { Case } from '../api/types'
import CaseCard from '../components/CaseCard'

export default function CasesPage() {
  const [cases, setCases] = useState<Case[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let ignore = false

    getCases()
      .then((data) => {
        if (!ignore) setCases(data)
      })
      .catch(() => {
        if (!ignore) setError('Die Vorgänge konnten nicht geladen werden.')
      })

    return () => {
      ignore = true
    }
  }, [])

  const activeCases = cases?.filter((caseItem) => caseItem.status !== 'done') ?? []
  const doneCases = cases?.filter((caseItem) => caseItem.status === 'done') ?? []

  return (
    <div className="page">
      <h1 className="page-title">Vorgänge</h1>

      {error && <p role="alert" className="error-message">{error}</p>}
      {!error && !cases && <p className="muted">Wird geladen …</p>}

      {cases?.length === 0 && (
        <p className="muted">
          Noch keine Vorgänge. <Link to="/letters/new" className="inline-link">Ersten Brief hinzufügen</Link>
        </p>
      )}

      {activeCases.length > 0 && (
        <section className="case-section">
          <h2 className="section-title">Aktiv ({activeCases.length})</h2>
          {activeCases.map((caseItem) => (
            <CaseCard key={caseItem.id} caseItem={caseItem} />
          ))}
        </section>
      )}

      {doneCases.length > 0 && (
        <section className="case-section">
          <h2 className="section-title">Erledigt ({doneCases.length})</h2>
          {doneCases.map((caseItem) => (
            <CaseCard key={caseItem.id} caseItem={caseItem} />
          ))}
        </section>
      )}
    </div>
  )
}