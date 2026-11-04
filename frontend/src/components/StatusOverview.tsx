import type { Dashboard } from '../api/types'

interface Props {
  dashboard: Dashboard
}

/** The Postfach-Status card: every case counted once, urgent cases first. */
export default function StatusOverview({ dashboard }: Props) {
  const groups = [
    { key: 'urgent', label: 'Dringend', count: dashboard.urgent },
    { key: 'open', label: 'Offen', count: dashboard.open },
    { key: 'waiting', label: 'Wartet', count: dashboard.waiting },
    { key: 'done', label: 'Erledigt', count: dashboard.done },
  ]

  return (
    <section className="card">
      <h2 className="card-title">Postfach-Status</h2>
      <p className="muted">{dashboard.total_cases} Vorgänge insgesamt</p>

      <div className="status-bar" aria-hidden="true">
        {groups.map(({ key, count }) => (
          <span key={key} className={`status-${key}`} style={{ flexGrow: count }} />
        ))}
      </div>

      <ul className="status-legend">
        {groups.map(({ key, label, count }) => (
          <li key={key}>
            <span className={`status-dot status-${key}`} aria-hidden="true" />
            {count} {label}
          </li>
        ))}
      </ul>
    </section>
  )
}