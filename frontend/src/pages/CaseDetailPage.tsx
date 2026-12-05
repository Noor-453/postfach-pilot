import { useEffect, useState } from 'react'
import type { CSSProperties } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { ArrowLeft, Circle, CircleCheck, Hourglass, Trash2 } from 'lucide-react'
import {
  deleteCase,
  deleteLetter,
  getCaseDetail,
  updateCaseStatus,
  updateLetterStatus,
} from '../api/client'
import type { CaseDetail, CaseStatus, Letter } from '../api/types'
import LetterCard from '../components/LetterCard'
import { getCategoryColor, getDeadlineBadge, STATUS_LABELS } from '../utils/cases'

// Symbols help people who don't read German well: ○ to do, ⏳ waiting, ✓ done
const STATUS_ICONS = { open: Circle, waiting: Hourglass, done: CircleCheck }

const STATUS_HINTS: Record<CaseStatus, string> = {
  open: 'Offen: du musst noch etwas tun',
  waiting: 'Wartet: du wartest auf eine Antwort',
  done: 'Erledigt: nichts mehr zu tun',
}

function StatusIcon({ status }: { status: CaseStatus }) {
  const Icon = STATUS_ICONS[status]
  return <Icon size={16} aria-hidden="true" />
}

// Each letter has its own status; the folder's status follows from its letters
const LETTER_STATUSES: CaseStatus[] = ['open', 'waiting', 'done']
const SUMMARY_LABELS: Record<CaseStatus, string> = {
  open: 'offen',
  waiting: 'wartet',
  done: 'erledigt',
}

export default function CaseDetailPage() {
  const { id } = useParams()
  const caseId = Number(id)
  const navigate = useNavigate()

  const [caseDetail, setCaseDetail] = useState<CaseDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isBusy, setIsBusy] = useState(false)

  useEffect(() => {
    let ignore = false

    getCaseDetail(caseId)
      .then((data) => {
        if (!ignore) setCaseDetail(data)
      })
      .catch(() => {
        if (!ignore) setError('Der Vorgang konnte nicht geladen werden.')
      })

    return () => {
      ignore = true
    }
  }, [caseId])

  /** Run a change while the buttons are disabled, and show a message if it fails. */
  async function runAction(action: () => Promise<void>, failureMessage: string) {
    setIsBusy(true)
    setError(null)

    try {
      await action()
    } catch {
      setError(failureMessage)
    } finally {
      setIsBusy(false)
    }
  }

  function changeStatus(status: CaseStatus) {
    void runAction(async () => {
      await updateCaseStatus(caseId, status)
      setCaseDetail(await getCaseDetail(caseId))
    }, 'Der Status konnte nicht geändert werden.')
  }

  function changeLetterStatus(letter: Letter, status: CaseStatus) {
    if (letter.status === status) return

    void runAction(async () => {
      await updateLetterStatus(letter.id, status)
      setCaseDetail(await getCaseDetail(caseId))
    }, 'Der Status des Briefs konnte nicht geändert werden.')
  }

  function removeLetter(letter: Letter) {
    if (!window.confirm('Diesen Brief und seine Datei endgültig löschen?')) return

    void runAction(async () => {
      await deleteLetter(letter.id)
      setCaseDetail(await getCaseDetail(caseId))
    }, 'Der Brief konnte nicht gelöscht werden.')
  }

  function removeCase() {
    if (!window.confirm('Diesen Vorgang mit allen Briefen endgültig löschen?')) return

    void runAction(async () => {
      await deleteCase(caseId)
      await navigate('/cases')
    }, 'Der Vorgang konnte nicht gelöscht werden.')
  }

  const backLink = (
    <Link to="/cases" className="text-action">
      <ArrowLeft size={16} aria-hidden="true" /> Alle Vorgänge
    </Link>
  )

  if (!caseDetail) {
    return (
      <div className="page">
        {backLink}
        {error ? (
          <p role="alert" className="error-message">{error}</p>
        ) : (
          <p className="muted">Wird geladen …</p>
        )}
      </div>
    )
  }

  const colorStyle = { '--category-color': getCategoryColor(caseDetail.category) } as CSSProperties
  const isDone = caseDetail.status === 'done'
  // How many letters have which status, e.g. "1 offen · 1 wartet"
  const statusSummary = LETTER_STATUSES.map((status) => ({
    status,
    count: caseDetail.letters.filter((letter) => letter.status === status).length,
  }))
    .filter((entry) => entry.count > 0)
    .map((entry) => `${entry.count} ${SUMMARY_LABELS[entry.status]}`)
    .join(' · ')
  // A folder closed as a whole (before letters had their own status) can still be reopened
  const closedAsWhole =
    isDone && caseDetail.letters.some((letter) => letter.status !== 'done')

  return (
    <div className="page">
      {backLink}

      <header style={colorStyle}>
        <span className="case-tab case-tab-standalone">{caseDetail.category}</span>
        <h1 className="page-title">{caseDetail.title}</h1>
        <div className="badge-row">
          <span className="badge">{STATUS_LABELS[caseDetail.status]}</span>
          {!isDone && (
            <span className={caseDetail.is_urgent ? 'badge badge-urgent' : 'badge'}>
              {getDeadlineBadge(caseDetail)}
            </span>
          )}
        </div>
        {statusSummary && <p className="muted">{statusSummary}</p>}
      </header>

      {error && <p role="alert" className="error-message">{error}</p>}

      <section className="case-section">
        <h2 className="section-title">Briefe ({caseDetail.letters.length})</h2>
        {caseDetail.letters.length === 0 ? (
          <p className="muted">Dieser Vorgang enthält noch keine Briefe.</p>
        ) : (
          caseDetail.letters.map((letter) => (
            <div
              key={letter.id}
              className={letter.status === 'done' ? 'letter-item letter-done' : 'letter-item'}
            >
              <LetterCard letter={letter} disabled={isBusy} onDelete={removeLetter} />
              <div className="status-switch" role="group" aria-label="Status dieses Briefs">
                {LETTER_STATUSES.map((status) => (
                  <button
                    key={status}
                    type="button"
                    className={letter.status === status ? 'button button-primary' : 'button'}
                    aria-pressed={letter.status === status}
                    disabled={isBusy}
                    onClick={() => changeLetterStatus(letter, status)}
                    title={STATUS_HINTS[status]}
                  >
                    <StatusIcon status={status} />
                    <span>{STATUS_LABELS[status]}</span>
                  </button>
                ))}
              </div>
            </div>
          ))
        )}
      </section>

      {closedAsWhole && (
        <div className="action-row">
          <button type="button" className="button button-primary" disabled={isBusy} onClick={() => changeStatus('open')}>
            Vorgang wieder öffnen
          </button>
        </div>
      )}

      <button type="button" className="text-action danger delete-case" disabled={isBusy} onClick={removeCase}>
        <Trash2 size={16} aria-hidden="true" /> Vorgang löschen
      </button>
    </div>
  )
}