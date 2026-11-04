import type { Case, CaseStatus } from '../api/types'

const MS_PER_DAY = 24 * 60 * 60 * 1000
// Fixed colours for known categories, based on the Figma design
const KNOWN_CATEGORY_COLORS: Record<string, string> = {
  krankenkasse: '#34d399',
  'behörde': '#6d8cff',
  beitragsservice: '#fb923c',
  finanzamt: '#c084fc',
  bank: '#fbbf24',
}

// Used for any other category
const FALLBACK_COLORS = ['#f472b6', '#2dd4bf', '#a3e635']

/** Count the days from today until a date given as YYYY-MM-DD. */
export function daysUntil(isoDate: string): number {
  const [year, month, day] = isoDate.split('-').map(Number)
  const target = new Date(year, month - 1, day)
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())

  return Math.round((target.getTime() - today.getTime()) / MS_PER_DAY)
}

/** Describe a deadline relative to today. */
export function formatDaysLeft(isoDate: string): string {
  const days = daysUntil(isoDate)

  if (days < 0) return 'Frist abgelaufen'
  if (days === 0) return 'Heute fällig'
  return days === 1 ? 'Noch 1 Tag' : `Noch ${days} Tage`
}

/** Return a category's fixed colour, or a stable fallback for other categories. */
export function getCategoryColor(category: string): string {
  const knownColor = KNOWN_CATEGORY_COLORS[category.trim().toLowerCase()]
  if (knownColor) return knownColor

  const sum = [...category].reduce((total, char) => total + char.charCodeAt(0), 0)
  return FALLBACK_COLORS[sum % FALLBACK_COLORS.length]
}

export const STATUS_LABELS: Record<CaseStatus, string> = {
  open: 'Offen',
  waiting: 'Wartet',
  done: 'Erledigt',
}

/** Return the deadline text shown on a case's badge. */
export function getDeadlineBadge(caseItem: Case): string {
  if (caseItem.status === 'done') return STATUS_LABELS.done
  if (caseItem.has_missed_deadline) return 'Frist verpasst'
  if (caseItem.next_deadline) return formatDaysLeft(caseItem.next_deadline)
  return 'Keine Frist'
}

/** Turn YYYY-MM-DD into the German format DD.MM.YYYY. */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.split('-')
  return `${day}.${month}.${year}`
}

/** Turn an amount such as "63.00" into "63,00 €". */
export function formatAmount(amount: string): string {
  return new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(
    Number(amount),
  )
}