const MS_PER_DAY = 24 * 60 * 60 * 1000
const CATEGORY_COLORS = ['#34d399', '#6d8cff', '#fb923c', '#c084fc', '#f472b6', '#2dd4bf']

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

/** Give each category a colour that stays the same on every visit. */
export function getCategoryColor(category: string): string {
  const sum = [...category].reduce((total, char) => total + char.charCodeAt(0), 0)
  return CATEGORY_COLORS[sum % CATEGORY_COLORS.length]
}