import { useEffect, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { Camera, FileCheck, FolderUp, Sparkles, TriangleAlert } from 'lucide-react'
import {
  ApiError,
  analyzeLetter,
  createCase,
  createLetter,
  deleteCase,
  deleteLetter,
  getCases,
  uploadLetterFile,
} from '../api/client'
import type { Case, LetterAnalysis } from '../api/types'

const NEW_CASE = 'new'
const MAX_FILE_SIZE = 15 * 1024 * 1024
const ALLOWED_FILE_TYPES = ['application/pdf', 'image/jpeg', 'image/png']
// Same categories the language model chooses from (app/letter_analysis.py)
const CATEGORY_SUGGESTIONS = [
  'Aufenthalt',
  'Meldewesen',
  'Krankenversicherung',
  'Rundfunkbeitrag',
  'Steuern',
  'Hochschule',
  'Arbeit',
  'Bank',
  'Wohnen',
  'Sonstiges',
]

// What the user sees for each error status of POST /api/letters/analyze
const ANALYZE_ERRORS: Record<number, string> = {
  400: 'Die Datei konnte nicht gelesen werden. Bitte wähle ein anderes Foto oder PDF.',
  413: 'Die Datei darf höchstens 15 MB groß sein.',
  415: 'Bitte wähle eine PDF-, JPEG- oder PNG-Datei.',
  422: 'Das sieht nicht wie ein Brief einer Behörde oder Firma aus. Die Datei wurde nicht gespeichert.',
  502: 'Die Analyse ist fehlgeschlagen. Bitte versuche es noch einmal oder trage die Angaben selbst ein.',
  503: 'Die Analyse ist gerade nicht verfügbar. Du kannst die Angaben selbst eintragen.',
  504: 'Die Analyse hat zu lange gedauert. Bitte versuche es noch einmal oder trage die Angaben selbst ein.',
}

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
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  // The model's suggestions; the user checks and corrects them before saving (F5)
  const [analysis, setAnalysis] = useState<LetterAnalysis | null>(null)
  // Changing this key rebuilds the form fields, so they show the new suggestions
  const [formKey, setFormKey] = useState(0)
  // The user confirmed that a probable duplicate is a different letter
  const [allowDuplicate, setAllowDuplicate] = useState(false)

  useEffect(() => {
    let ignore = false

    getCases()
      .then((data) => {
        // All folders, also finished ones: a new TK letter still belongs in the TK folder
        if (!ignore) setCases(data)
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
      setAnalysis(null)
      setAllowDuplicate(false)
    }
  }

  async function handleAnalyze() {
    if (!file) return

    setIsAnalyzing(true)
    setError(null)

    try {
      const result = await analyzeLetter(file)
      setAnalysis(result)
      setAllowDuplicate(false)
      // F7: pick the suggested folder; the user can still change it
      setSelectedCase(result.suggested_case ? String(result.suggested_case.case_id) : NEW_CASE)
      setFormKey((key) => key + 1)
    } catch (caught) {
      const status = caught instanceof ApiError ? caught.status : 0
      setError(
        ANALYZE_ERRORS[status] ??
          'Die Analyse ist fehlgeschlagen. Du kannst die Angaben selbst eintragen.',
      )
      // F3 / NF2: a rejected document is not kept
      if (status === 422) setFile(null)
    } finally {
      setIsAnalyzing(false)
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
        <p className="muted">Foto oder PDF hochladen, analysieren lassen und Angaben prüfen</p>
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

          {file && (
            <button
              type="button"
              className="button button-primary"
              onClick={() => void handleAnalyze()}
              disabled={isAnalyzing || isSaving}
            >
              <Sparkles size={18} aria-hidden="true" />
              {isAnalyzing ? 'Brief wird gelesen …' : 'Brief analysieren'}
            </button>
          )}

          {analysis?.duplicate && !allowDuplicate && (
            <div role="alert" className="duplicate-notice">
              <p>
                <TriangleAlert size={18} aria-hidden="true" className="notice-icon" />{' '}
                <strong>Wahrscheinlich schon gespeichert</strong> im Ordner „
                {analysis.duplicate.case_title}“.
              </p>
              <div className="action-row">
                <Link className="button" to={`/cases/${analysis.duplicate.case_id}`}>
                  Zum Ordner
                </Link>
                <button type="button" className="button" onClick={() => setAllowDuplicate(true)}>
                  Trotzdem speichern
                </button>
              </div>
            </div>
          )}

          {analysis && (
            <div role="status" className="analysis-notice">
              <p>
                <TriangleAlert size={18} aria-hidden="true" className="notice-icon" />{' '}
                <strong>Automatisch erkannt.</strong> Bitte prüfe alle Angaben vor dem Speichern.
              </p>
              {analysis.suggested_case && (
                <p>
                  <strong>Ordner:</strong> {analysis.suggested_case.case_title} –{' '}
                  {analysis.suggested_case.reason}
                </p>
              )}
              {!analysis.deadline && analysis.deadline_note && (
                <p>
                  <strong>Hinweis zur Frist:</strong> {analysis.deadline_note}
                </p>
              )}
            </div>
          )}
        </section>

        <section key={`case-${formKey}`} className="card form-fields">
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
                <input
                  name="title"
                  required
                  maxLength={200}
                  placeholder="z. B. Rundfunkbeitrag"
                  defaultValue={analysis?.case_title ?? ''}
                />
              </label>
              <label className="field">
                Kategorie *
                <input
                  name="category"
                  required
                  maxLength={50}
                  list="category-suggestions"
                  defaultValue={analysis?.category ?? ''}
                />
                <datalist id="category-suggestions">
                  {CATEGORY_SUGGESTIONS.map((category) => (
                    <option key={category} value={category} />
                  ))}
                </datalist>
              </label>
            </>
          )}
        </section>

        <section key={`letter-${formKey}`} className="card form-fields">
          <h2 className="card-title">Angaben zum Brief</h2>

          <label className="field">
            Absender *
            <input name="sender" required maxLength={200} defaultValue={analysis?.sender ?? ''} />
          </label>
          <label className="field">
            Art des Briefs
            <input
              name="letter_type"
              maxLength={100}
              placeholder="z. B. Mahnung"
              defaultValue={analysis?.letter_type ?? ''}
            />
          </label>
          <label className="field">
            Aktenzeichen
            <input
              name="reference_number"
              maxLength={100}
              defaultValue={analysis?.reference_number ?? ''}
            />
          </label>

          <div className="field-grid">
            <label className="field">
              Datum
              <input name="letter_date" type="date" defaultValue={analysis?.letter_date ?? ''} />
            </label>
            <label className="field">
              Frist
              <input name="deadline" type="date" defaultValue={analysis?.deadline ?? ''} />
            </label>
          </div>

          <label className="field">
            Betrag in Euro
            <input
              name="amount"
              type="number"
              min="0"
              max="99999999.99"
              step="0.01"
              defaultValue={analysis?.amount ?? ''}
            />
          </label>
        </section>

        <button
          type="submit"
          className="button button-primary"
          disabled={isSaving || isAnalyzing || (Boolean(analysis?.duplicate) && !allowDuplicate)}
        >
          {isSaving ? 'Wird gespeichert …' : 'Brief speichern'}
        </button>
      </form>
    </div>
  )
}
