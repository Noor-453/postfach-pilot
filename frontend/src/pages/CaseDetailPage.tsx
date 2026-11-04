import { useEffect, useState } from 'react'
import type { CSSProperties } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { ArrowLeft, Trash2 } from 'lucide-react'
import { deleteCase, deleteLetter, getCaseDetail, updateCaseStatus } from '../api/client'
import type { CaseDetail, CaseStatus, Letter } from '../api/types'
import LetterCard from '../components/LetterCard'
import { getCategoryColor, getDeadlineBadge, STATUS_LABELS } from '../utils/cases'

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
      </header>

      {error && <p role="alert" className="error-message">{error}</p>}

      <section className="case-section">
        <h2 className="section-title">Briefe ({caseDetail.letters.length})</h2>
        {caseDetail.letters.length === 0 ? (
          <p className="muted">Dieser Vorgang enthält noch keine Briefe.</p>
        ) : (
          caseDetail.letters.map((letter) => (
            <LetterCard key={letter.id} letter={letter} disabled={isBusy} onDelete={removeLetter} />
          ))
        )}
      </section>

      <div className="action-row">
        {isDone ? (
          <button type="button" className="button button-primary" disabled={isBusy} onClick={() => changeStatus('open')}>
            Wieder öffnen
          </button>
        ) : (
          <>
            <button type="button" className="button button-primary" disabled={isBusy} onClick={() => changeStatus('done')}>
              Als erledigt markieren
            </button>
            <button
              type="button"
              className="button"
              disabled={isBusy}
              onClick={() => changeStatus(caseDetail.status === 'waiting' ? 'open' : 'waiting')}
            >
              {caseDetail.status === 'waiting' ? 'Wieder offen' : 'Auf Antwort warten'}
            </button>
          </>
        )}
      </div>

      <button type="button" className="text-action danger delete-case" disabled={isBusy} onClick={removeCase}>
        <Trash2 size={16} aria-hidden="true" /> Vorgang löschen
      </button>
    </div>
  )
}