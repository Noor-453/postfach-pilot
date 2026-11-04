import { useEffect, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { useNavigate } from 'react-router'
import { Camera, FileCheck, FolderUp } from 'lucide-react'
import {
  createCase,
  createLetter,
  deleteCase,
  deleteLetter,
  getCases,
  uploadLetterFile,
} from '../api/client'
import type { Case } from '../api/types'

const NEW_CASE = 'new'
const MAX_FILE_SIZE = 15 * 1024 * 1024
const ALLOWED_FILE_TYPES = ['application/pdf', 'image/jpeg', 'image/png']
const CATEGORY_SUGGESTIONS = [
  'Behörde',
  'Krankenkasse',
  'Beitragsservice',
  'Finanzamt',
  'Bank',
  'Hochschule',
  'Vermieter',
]

/** Read a form field as trimmed text. */
function getText(form: FormData, name: string): string {
  return String(form.get(name) ?? '').trim()
}

/** Read an optional form field, turning an empty value into null. */
function getOptionalText(form: FormData, name: string): string | null {
  return getText(form, name) || null
}

export default function AddLetterPage() {
  const navigate = useNavigate()

  const [cases, setCases] = useState<Case[]>([])
  const [selectedCase, setSelectedCase] = useState(NEW_CASE)
  const [file, setFile] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isSaving, setIsSaving] = useState(false)

  useEffect(() => {
    let ignore = false

    getCases()
      .then((data) => {
        if (!ignore) setCases(data.filter((caseItem) => caseItem.status !== 'done'))
      })
      .catch(() => {
        if (!ignore) setError('Bestehende Vorgänge konnten nicht geladen werden.')
      })

    return () => {
      ignore = true
    }
  }, [])

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const chosenFile = event.target.files?.[0]
    // Allows choosing the same file again after an error
    event.target.value = ''

    if (!chosenFile) return

    if (!ALLOWED_FILE_TYPES.includes(chosenFile.type)) {
      setError('Bitte wähle eine PDF-, JPEG- oder PNG-Datei.')
    } else if (chosenFile.size > MAX_FILE_SIZE) {
      setError('Die Datei darf höchstens 15 MB groß sein.')
    } else {
      setError(null)
      setFile(chosenFile)
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!file) {
      setError('Bitte wähle zuerst eine Datei aus.')
      return
    }

    const form = new FormData(event.currentTarget)
    let createdCaseId: number | null = null
    let createdLetterId: number | null = null

    setIsSaving(true)
    setError(null)

    try {
      let caseId = Number(selectedCase)

      if (selectedCase === NEW_CASE) {
        const newCase = await createCase({
          title: getText(form, 'title'),
          category: getText(form, 'category'),
        })
        createdCaseId = newCase.id
        caseId = newCase.id
      }

      const letter = await createLetter({
        case_id: caseId,
        sender: getText(form, 'sender'),
        letter_type: getOptionalText(form, 'letter_type'),
        letter_date: getOptionalText(form, 'letter_date'),
        reference_number: getOptionalText(form, 'reference_number'),
        amount: getOptionalText(form, 'amount'),
        deadline: getOptionalText(form, 'deadline'),
      })
      createdLetterId = letter.id

      await uploadLetterFile(letter.id, file)
      await navigate(`/cases/${caseId}`)
    } catch {
      // Remove what was already saved, so trying again doesn't create duplicates
      try {
        if (createdCaseId !== null) {
          await deleteCase(createdCaseId)
        } else if (createdLetterId !== null) {
          await deleteLetter(createdLetterId)
        }
      } catch {
        // The error message below still applies if the cleanup also fails
      }

      setError('Der Brief konnte nicht gespeichert werden. Bitte prüfe die Datei und die Angaben.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="page">
      <div>
        <h1 className="page-title">Neuer Brief</h1>
        <p className="muted">Foto oder PDF hochladen und Angaben eintragen</p>
      </div>

      {error && <p role="alert" className="error-message">{error}</p>}

      <form className="page" onSubmit={(event) => void handleSubmit(event)}>
        <section className="card upload-card">
          <div className="action-row">
            <label className="button">
              <Camera size={18} aria-hidden="true" /> Foto aufnehmen
              <input
                className="visually-hidden"
                type="file"
                accept="image/*"
                capture="environment"
                onChange={handleFileChange}
              />
            </label>
            <label className="button">
              <FolderUp size={18} aria-hidden="true" /> Datei wählen
              <input
                className="visually-hidden"
                type="file"
                accept="application/pdf,image/jpeg,image/png"
                onChange={handleFileChange}
              />
            </label>
          </div>

          <p className="muted file-status">
            {file ? (
              <>
                <FileCheck size={16} aria-hidden="true" /> {file.name}
              </>
            ) : (
              'PDF, JPEG oder PNG, höchstens 15 MB'
            )}
          </p>
        </section>

        <section className="card form-fields">
          <h2 className="card-title">Vorgang</h2>

          <label className="field">
            Zuordnung
            <select value={selectedCase} onChange={(event) => setSelectedCase(event.target.value)}>
              <option value={NEW_CASE}>Neuer Vorgang</option>
              {cases.map((caseItem) => (
                <option key={caseItem.id} value={caseItem.id}>
                  {caseItem.title} ({caseItem.category})
                </option>
              ))}
            </select>
          </label>

          {selectedCase === NEW_CASE && (
            <>
              <label className="field">
                Titel *
                <input name="title" required maxLength={200} placeholder="z. B. Rundfunkbeitrag" />
              </label>
              <label className="field">
                Kategorie *
                <input name="category" required maxLength={50} list="category-suggestions" />
                <datalist id="category-suggestions">
                  {CATEGORY_SUGGESTIONS.map((category) => (
                    <option key={category} value={category} />
                  ))}
                </datalist>
              </label>
            </>
          )}
        </section>

        <section className="card form-fields">
          <h2 className="card-title">Angaben zum Brief</h2>

          <label className="field">
            Absender *
            <input name="sender" required maxLength={200} />
          </label>
          <label className="field">
            Art des Briefs
            <input name="letter_type" maxLength={100} placeholder="z. B. Mahnung" />
          </label>
          <label className="field">
            Aktenzeichen
            <input name="reference_number" maxLength={100} />
          </label>

          <div className="field-grid">
            <label className="field">
              Datum
              <input name="letter_date" type="date" />
            </label>
            <label className="field">
              Frist
              <input name="deadline" type="date" />
            </label>
          </div>

          <label className="field">
            Betrag in Euro
            <input name="amount" type="number" min="0" max="99999999.99" step="0.01" />
          </label>
        </section>

        <button type="submit" className="button button-primary" disabled={isSaving}>
          {isSaving ? 'Wird gespeichert …' : 'Brief speichern'}
        </button>
      </form>
    </div>
  )
}