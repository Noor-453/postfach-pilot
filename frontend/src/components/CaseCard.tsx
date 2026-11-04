import type { CSSProperties } from 'react'
import { Link } from 'react-router'
import type { Case } from '../api/types'
import { daysUntil, formatDaysLeft, getCategoryColor } from '../utils/cases'

interface Props {
  caseItem: Case
}

/** One case as a folder card that links to its detail screen. */
export default function CaseCard({ caseItem }: Props) {
  const { id, title, category, letter_count, next_deadline, is_urgent, has_missed_deadline } =
    caseItem
  const hasUpcomingDeadline = next_deadline !== null && daysUntil(next_deadline) >= 0

  let badge = 'Keine Frist'
  if (has_missed_deadline) {
    badge = 'Frist verpasst'
  } else if (next_deadline) {
    badge = formatDaysLeft(next_deadline)
  }

  const colorStyle = { '--category-color': getCategoryColor(category) } as CSSProperties

  return (
    <Link to={`/cases/${id}`} className="case-card" style={colorStyle}>
      <span className="case-tab">{category}</span>
      <span className="case-body">
        <span className="case-text">
          <strong>{title}</strong>
          <span className="case-meta">
            {letter_count} {letter_count === 1 ? 'Brief' : 'Briefe'}
            {has_missed_deadline && hasUpcomingDeadline && next_deadline
              ? ` · Nächste Frist: ${formatDaysLeft(next_deadline)}`
              : ''}
          </span>
        </span>
        <span className={is_urgent ? 'badge badge-urgent' : 'badge'}>{badge}</span>
      </span>
    </Link>
  )
}