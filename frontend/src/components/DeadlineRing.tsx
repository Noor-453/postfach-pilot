import type { CSSProperties } from 'react'
import { Link } from 'react-router'
import type { Case } from '../api/types'
import { daysUntil, formatDate } from '../utils/cases'

// The ring is empty 30 days before a deadline and full on the day itself
const RING_DAYS = 30

interface Props {
  cases: Case[]
}

/** Find the open folder whose deadline comes next (missed deadlines are in the card stack). */
function findNextUpcoming(cases: Case[]): Case | null {
  const upcoming = cases.filter(
    (caseItem) => caseItem.next_deadline !== null && daysUntil(caseItem.next_deadline) >= 0,
  )
  upcoming.sort((a, b) => daysUntil(a.next_deadline!) - daysUntil(b.next_deadline!))
  return upcoming[0] ?? null
}

/** Countdown ring: how many days until the next deadline. */
export default function DeadlineRing({ cases }: Props) {
  const next = findNextUpcoming(cases)

  if (!next || !next.next_deadline) {
    return (
      <section className="deadline-ring-card" aria-label="Nächste Frist">
        <div className="deadline-ring deadline-ring-free" aria-hidden="true">
          <div className="deadline-ring-center">✓</div>
        </div>
        <div>
          <p className="deadline-ring-label">Nächste Frist</p>
          <p className="deadline-ring-title">Keine anstehende Frist</p>
          <p className="muted">Durchatmen. Gerade läuft keine Frist ab.</p>
        </div>
      </section>
    )
  }

  const days = daysUntil(next.next_deadline)
  // 0 days left = full ring, RING_DAYS or more = almost empty (a sliver stays visible)
  const filled = Math.max(0.04, Math.min(1, 1 - days / RING_DAYS))
  const ringStyle = { '--ring-fill': `${Math.round(filled * 100)}%` } as CSSProperties
  const dayWord = days === 1 ? 'Tag' : 'Tage'

  return (
    <Link to={`/cases/${next.id}`} className="deadline-ring-card" aria-label={`Nächste Frist: ${next.title}, ${days === 0 ? 'heute' : `in ${days} ${dayWord}`}`}>
      <div className="deadline-ring" style={ringStyle} aria-hidden="true">
        <div className="deadline-ring-center">
          {days === 0 ? (
            <span className="deadline-ring-today">HEUTE</span>
          ) : (
            <>
              <b>{days}</b>
              <span>{dayWord}</span>
            </>
          )}
        </div>
      </div>
      <div className="deadline-ring-text">
        <p className="deadline-ring-label">Nächste Frist</p>
        <p className="deadline-ring-title">{next.title}</p>
        <p className="muted">
          {next.category} · {formatDate(next.next_deadline)}
        </p>
      </div>
    </Link>
  )
}