import { useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { useNavigate } from 'react-router'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import type { Case } from '../api/types'
import { daysUntil, formatAmount, getDeadlineBadge } from '../utils/cases'

// How far (in px) a card must be dragged before it flips to the next one
const SWIPE_DISTANCE = 70
// Moving less than this counts as a tap, not a swipe
const TAP_TOLERANCE = 6

interface Props {
  cases: Case[]
}

/** Which status colour a folder gets: pink, yellow or blue (like everywhere in the app). */
function toneOf(caseItem: Case): 'urgent' | 'waiting' | 'open' {
  if (caseItem.has_missed_deadline || caseItem.is_urgent) return 'urgent'
  if (caseItem.status === 'waiting') return 'waiting'
  return 'open'
}

/** Badge text with more detail for missed deadlines ("Seit 21 Tagen überfällig"). */
function badgeText(caseItem: Case): string {
  if (caseItem.has_missed_deadline && caseItem.next_deadline) {
    const days = -daysUntil(caseItem.next_deadline)
    if (days > 0) return days === 1 ? 'Seit 1 Tag überfällig' : `Seit ${days} Tagen überfällig`
  }
  if (caseItem.status === 'waiting' && !caseItem.next_deadline) return 'Wartet'
  return getDeadlineBadge(caseItem)
}

/**
 * The open folders as a stack of cards: swipe (or use the arrows) to flip
 * through them, tap a card to open the folder. Like flash cards.
 */
export default function FolderStack({ cases }: Props) {
  const navigate = useNavigate()
  const [index, setIndex] = useState(0)
  const [dragX, setDragX] = useState(0)
  const [dragging, setDragging] = useState(false)
  const startX = useRef(0)
  const moved = useRef(false)

  if (cases.length === 0) {
    return (
      <section className="folder-stack folder-stack-empty card">
        <p className="card-title">Alles erledigt 🎉</p>
        <p className="muted">Du hast gerade keine offenen Vorgänge.</p>
      </section>
    )
  }

  // Keep the index valid if the list got shorter
  const current = Math.min(index, cases.length - 1)
  const caseItem = cases[current]
  const tone = toneOf(caseItem)

  function go(step: number) {
    // Wraps around: after the last card comes the first one again
    setIndex((current + step + cases.length) % cases.length)
  }

  function onPointerDown(event: PointerEvent<HTMLDivElement>) {
    startX.current = event.clientX
    moved.current = false
    setDragging(true)
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  function onPointerMove(event: PointerEvent<HTMLDivElement>) {
    if (!dragging) return
    const dx = event.clientX - startX.current
    if (Math.abs(dx) > TAP_TOLERANCE) moved.current = true
    setDragX(dx)
  }

  function onPointerUp() {
    if (!dragging) return
    setDragging(false)
    if (dragX <= -SWIPE_DISTANCE) go(1)
    else if (dragX >= SWIPE_DISTANCE) go(-1)
    else if (!moved.current) navigate(`/cases/${caseItem.id}`) // a tap opens the folder
    setDragX(0)
  }

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === 'ArrowRight') go(1)
    if (event.key === 'ArrowLeft') go(-1)
    if (event.key === 'Enter') navigate(`/cases/${caseItem.id}`)
  }

  // The next two cards peek out behind the top one, in their own colours
  const behind = [1, 2]
    .filter((offset) => offset < cases.length)
    .map((offset) => cases[(current + offset) % cases.length])

  const cardStyle = {
    transform: `translateX(${dragX}px) rotate(${dragX / 25}deg)`,
    transition: dragging ? 'none' : undefined,
  }

  return (
    <section className="folder-stack" aria-roledescription="Kartenstapel" aria-label="Offene Vorgänge">
      <div className="folder-stack-head">
        <h2 className="section-title">Jetzt dran</h2>
        <span className="folder-stack-count">
          {current + 1} / {cases.length}
        </span>
      </div>

      <div className="folder-stack-cards">
        {behind
          .slice()
          .reverse()
          .map((behindCase, position) => (
            <div
              key={behindCase.id}
              className={`folder-card-behind tone-${toneOf(behindCase)} behind-${behind.length - position}`}
              aria-hidden="true"
            />
          ))}

        <div
          className={`folder-card tone-${tone}`}
          style={cardStyle}
          role="button"
          tabIndex={0}
          aria-label={`${caseItem.title}, ${badgeText(caseItem)}. Pfeiltasten zum Blättern, Enter zum Öffnen.`}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={() => {
            setDragging(false)
            setDragX(0)
          }}
          onKeyDown={onKeyDown}
        >
          <span className={`badge badge-${tone}`}>{badgeText(caseItem)}</span>
          {caseItem.open_amount && (
            <p className="folder-card-amount">{formatAmount(caseItem.open_amount)}</p>
          )}
          <p className="folder-card-title">{caseItem.title}</p>
          <p className="muted">
            {caseItem.category} · {caseItem.letter_count} {caseItem.letter_count === 1 ? 'Brief' : 'Briefe'}
          </p>
          <span className="folder-card-open">Öffnen →</span>
        </div>
      </div>

      {cases.length > 1 && (
        <div className="folder-stack-controls">
          <button type="button" className="button folder-stack-arrow" onClick={() => go(-1)} aria-label="Vorheriger Vorgang">
            <ArrowLeft size={18} aria-hidden="true" />
          </button>
          <div className="folder-stack-dots" aria-hidden="true">
            {cases.map((dotCase, dotIndex) => (
              <span key={dotCase.id} className={dotIndex === current ? 'dot dot-active' : 'dot'} />
            ))}
          </div>
          <button type="button" className="button folder-stack-arrow" onClick={() => go(1)} aria-label="Nächster Vorgang">
            <ArrowRight size={18} aria-hidden="true" />
          </button>
        </div>
      )}
      <p className="folder-stack-hint muted">Wischen zum Blättern · Tippen zum Öffnen</p>
    </section>
  )
}