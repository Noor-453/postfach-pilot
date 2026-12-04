import { useState } from 'react'
import { FileText, Trash2 } from 'lucide-react'
import { openLetterFile } from '../api/client'
import type { Letter } from '../api/types'
import { formatAmount, formatDate } from '../utils/cases'

interface Props {
  letter: Letter
  disabled: boolean
  onDelete: (letter: Letter) => void
}

/** One letter with the details stored for it. */
export default function LetterCard({ letter, disabled, onDelete }: Props) {
  const [fileError, setFileError] = useState(false)

  function handleOpenFile() {
    setFileError(false)
    openLetterFile(letter.id).catch(() => setFileError(true))
  }

  const details = [
    { label: 'Datum', value: letter.letter_date && formatDate(letter.letter_date) },
    { label: 'Aktenzeichen', value: letter.reference_number },
    { label: 'Betrag', value: letter.amount && formatAmount(letter.amount) },
    { label: 'Frist', value: letter.deadline && formatDate(letter.deadline) },
  ]

  return (
    <article className="card letter-card">
      <h3 className="card-title">{letter.letter_type ?? 'Brief'}</h3>
      <p className="muted">{letter.sender}</p>

      <dl className="letter-details">
        {details.map(({ label, value }) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value ?? '–'}</dd>
          </div>
        ))}
      </dl>

      <div className="letter-actions">
        {letter.has_file ? (
          <button type="button" className="text-action" onClick={handleOpenFile}>
            <FileText size={16} aria-hidden="true" /> Datei öffnen
          </button>
        ) : (
          <span className="muted">Keine Datei</span>
        )}
        <button type="button" className="text-action danger" disabled={disabled} onClick={() => onDelete(letter)}>
          <Trash2 size={16} aria-hidden="true" /> Brief löschen
        </button>
      </div>

      {fileError && <p role="alert" className="error-message">Die Datei konnte nicht geöffnet werden.</p>}
    </article>
  )
}