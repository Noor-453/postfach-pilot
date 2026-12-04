import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router'
import { MessageCircle, Send, SendHorizontal, Trash2 } from 'lucide-react'
import { ApiError, askChat } from '../api/client'
import type { Case, ChatTurn } from '../api/types'
import { useAuth } from '../auth/context'
import { getDeadlineBadge } from '../utils/cases'

const SUGGESTED_QUESTIONS = [
  'Was ist noch offen?',
  'Was muss ich diese Woche bezahlen?',
  'Welche Fristen sind verpasst?',
]

// Earlier messages sent along, so the assistant understands "Bis wann?"
const HISTORY_SENT = 6

interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  text: string
  cases?: Case[]
  isError?: boolean
}

/** Each user has her own chat in this browser (NF1). */
function storageKey(userId: number): string {
  return `postfach-pilot-chat-${userId}`
}

/** Load the saved chat. Blocked or damaged storage simply starts an empty chat. */
function loadMessages(userId: number): ChatMessage[] {
  try {
    const saved = localStorage.getItem(storageKey(userId))
    return saved ? (JSON.parse(saved) as ChatMessage[]) : []
  } catch {
    return []
  }
}

/** Turn a backend error into a message the user understands. */
function errorText(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 503) return 'Der Assistent ist gerade nicht erreichbar. Läuft Ollama?'
    if (error.status === 504) return 'Der Assistent hat zu lange gebraucht. Bitte frag noch einmal.'
    if (error.status === 502) return 'Die Antwort des Assistenten war unbrauchbar. Bitte frag noch einmal.'
  }
  return 'Die Frage konnte gerade nicht beantwortet werden.'
}

/** The assistant's small round avatar: a paper plane, like the app's name. */
function PilotAvatar() {
  return (
    <span className="chat-avatar" aria-hidden="true">
      <SendHorizontal size={16} />
    </span>
  )
}

export default function ChatPage() {
  const { user } = useAuth()
  // RequireAuth only shows this page when logged in
  const userId = user?.id ?? 0

  const [messages, setMessages] = useState<ChatMessage[]>(() => loadMessages(userId))
  const [input, setInput] = useState('')
  const [isAnswering, setIsAnswering] = useState(false)

  useEffect(() => {
    try {
      localStorage.setItem(storageKey(userId), JSON.stringify(messages))
    } catch {
      // The chat still works for this visit if the browser blocks storage
    }
  }, [messages, userId])

  // Scroll to the newest message (and to "Antwort wird gesucht …") automatically
  useEffect(() => {
    window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'smooth' })
  }, [messages.length, isAnswering])

  function addMessage(message: Omit<ChatMessage, 'id'>) {
    setMessages((current) => [...current, { ...message, id: Date.now() + current.length }])
  }

  async function askQuestion(question: string) {
    const text = question.trim()
    if (!text || isAnswering) return

    // Only real answers count as history, not error messages
    const history: ChatTurn[] = messages
      .filter((message) => !message.isError)
      .slice(-HISTORY_SENT)
      .map(({ role, text: messageText }) => ({ role, text: messageText }))

    addMessage({ role: 'user', text })
    setInput('')
    setIsAnswering(true)

    try {
      const reply = await askChat(text, history)
      addMessage({ role: 'assistant', text: reply.answer, cases: reply.cases })
    } catch (error) {
      addMessage({ role: 'assistant', text: errorText(error), isError: true })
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
        <p className="muted">Antworten stützen sich nur auf deine gespeicherten Briefe. Keine Rechtsberatung.</p>
      </div>

      <div className="chat-messages" aria-live="polite">
        {messages.length === 0 && (
          <div className="chat-empty">
            <MessageCircle size={32} aria-hidden="true" />
            <p className="chat-empty-title">Wie kann ich dir heute helfen?</p>
          </div>
        )}
        {messages.map((message) =>
          message.role === 'user' ? (
            <div key={message.id} className="chat-row chat-row-user">
              <div className="chat-message chat-user">
                <p>{message.text}</p>
              </div>
            </div>
          ) : (
            <div key={message.id} className="chat-row chat-row-assistant">
              <PilotAvatar />
              <div className={message.isError ? 'chat-message chat-assistant chat-error' : 'chat-message chat-assistant'}>
                <span className="chat-name">Pilot</span>
                <p>{message.text}</p>
                {message.cases && message.cases.length > 0 && (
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
            </div>
          ),
        )}
        {isAnswering && (
          <div className="chat-row chat-row-assistant">
            <PilotAvatar />
            <div className="chat-message chat-assistant chat-typing" role="status" aria-label="Antwort wird gesucht">
              <span />
              <span />
              <span />
            </div>
          </div>
        )}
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
            maxLength={500}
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