import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router'
import { MessageCircle, Send, Trash2 } from 'lucide-react'
import { getDashboard } from '../api/client'
import type { Case } from '../api/types'
import { getDeadlineBadge } from '../utils/cases'

const STORAGE_KEY = 'postfach-pilot-chat'
const SUGGESTED_QUESTIONS = ['Was ist noch offen?', 'Welche Fristen sind verpasst?']

interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  text: string
  cases?: Case[]
}

type Answer = Pick<ChatMessage, 'text' | 'cases'>

/** Load the saved chat. Blocked or damaged storage simply starts an empty chat. */
function loadMessages(): ChatMessage[] {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    return saved ? (JSON.parse(saved) as ChatMessage[]) : []
  } catch {
    return []
  }
}

/** Answer the supported questions from stored data. The AI replaces this in M2. */
async function getAnswer(question: string): Promise<Answer> {
  const normalized = question.toLowerCase()
  const asksForMissed = normalized.includes('verpasst')

  if (!asksForMissed && !normalized.includes('offen')) {
    return {
      text: 'Freie Fragen beantworte ich erst mit der KI-Anbindung. Probiere bis dahin eine der vorgeschlagenen Fragen aus.',
    }
  }

  const { open_cases: openCases } = await getDashboard()

  if (asksForMissed) {
    const missedCases = openCases.filter((caseItem) => caseItem.has_missed_deadline)
    return missedCases.length > 0
      ? { text: `Bei ${missedCases.length} Vorgängen wurde eine Frist verpasst:`, cases: missedCases }
      : { text: 'Du hast aktuell keine verpassten Fristen.' }
  }

  return openCases.length > 0
    ? { text: `Du hast ${openCases.length} offene Vorgänge:`, cases: openCases }
    : { text: 'Du hast aktuell keine offenen Vorgänge.' }
}

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>(loadMessages)
  const [input, setInput] = useState('')
  const [isAnswering, setIsAnswering] = useState(false)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(messages))
    } catch {
      // The chat still works for this visit if the browser blocks storage
    }
  }, [messages])

  function addMessage(message: Omit<ChatMessage, 'id'>) {
    setMessages((current) => [...current, { ...message, id: current.length + 1 }])
  }

  async function askQuestion(question: string) {
    const text = question.trim()
    if (!text || isAnswering) return

    addMessage({ role: 'user', text })
    setInput('')
    setIsAnswering(true)

    try {
      addMessage({ role: 'assistant', ...(await getAnswer(text)) })
    } catch {
      addMessage({ role: 'assistant', text: 'Deine Daten konnten gerade nicht geladen werden.' })
    } finally {
      setIsAnswering(false)
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void askQuestion(input)
  }

  function clearHistory() {
    if (window.confirm('Den gesamten Chatverlauf löschen?')) {
      setMessages([])
    }
  }

  return (
    <div className="page chat-page">
      <div>
        <h1 className="page-title">Frag dein Postfach</h1>
        <p className="muted">Antworten stützen sich nur auf deine gespeicherten Vorgänge.</p>
      </div>

      <div className="chat-messages" aria-live="polite">
                {messages.length === 0 && (
          <div className="chat-empty">
            <MessageCircle size={32} aria-hidden="true" />
            <p className="chat-empty-title">Wie kann ich dir heute helfen?</p>
          </div>
        )}
        {messages.map((message) => (
          <div key={message.id} className={`chat-message chat-${message.role}`}>
            <p>{message.text}</p>
            {message.cases && (
              <ul className="chat-sources">
                {message.cases.map((caseItem) => (
                  <li key={caseItem.id}>
                    <Link to={`/cases/${caseItem.id}`} className="inline-link">
                      {caseItem.title}
                    </Link>
                    <span className="muted"> · {getDeadlineBadge(caseItem)}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
        {isAnswering && <p className="muted">Antwort wird gesucht …</p>}
      </div>

      {messages.length > 0 && (
        <button type="button" className="text-action danger delete-case" onClick={clearHistory}>
          <Trash2 size={16} aria-hidden="true" /> Verlauf löschen
        </button>
      )}

      <div className="chat-composer">
        <div className="chat-suggestions">
          {SUGGESTED_QUESTIONS.map((question) => (
            <button
              key={question}
              type="button"
              className="chip"
              disabled={isAnswering}
              onClick={() => void askQuestion(question)}
            >
              {question}
            </button>
          ))}
        </div>

        <form className="chat-form" onSubmit={handleSubmit}>
          <input
            aria-label="Frage eingeben"
            placeholder="Frage stellen …"
            value={input}
            onChange={(event) => setInput(event.target.value)}
          />
          <button type="submit" className="button chat-send" aria-label="Frage senden" disabled={isAnswering}>
            <Send size={18} aria-hidden="true" />
          </button>
        </form>
      </div>
    </div>
  )
}