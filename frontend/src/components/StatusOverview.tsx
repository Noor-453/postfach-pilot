import type { Dashboard } from '../api/types'

interface Props {
  dashboard: Dashboard
}

/** The Postfach-Status as four coloured tiles: every case counted once, urgent cases first. */
export default function StatusOverview({ dashboard }: Props) {
  const groups = [
    { key: 'urgent', label: 'dringend', count: dashboard.urgent },
    { key: 'open', label: 'offen', count: dashboard.open },
    { key: 'waiting', label: 'wartet', count: dashboard.waiting },
    { key: 'done', label: 'erledigt', count: dashboard.done },
  ]

  return (
    <section className="status-overview" aria-label={`Postfach-Status: ${dashboard.total_cases} Vorgänge insgesamt`}>
      <ul className="status-tiles">
        {groups.map(({ key, label, count }) => (
          <li key={key} className={`status-tile status-${key}`}>
            <b>{count}</b>
            <span>{label}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}