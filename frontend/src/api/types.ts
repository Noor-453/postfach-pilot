export type CaseStatus = 'open' | 'waiting' | 'done'

export interface User {
  id: number
  email: string
  name: string
}

/** Answer of POST /api/auth/login and /api/auth/register. */
export interface TokenResponse {
  access_token: string
  token_type: 'bearer'
  user: User
}

export interface Letter {
  id: number
  case_id: number
  sender: string
  letter_type: string | null
  letter_date: string | null
  reference_number: string | null
  amount: string | null
  deadline: string | null
  has_file: boolean
  // Each letter has its own status (one folder, several deadlines)
  status: CaseStatus
  created_at: string
}

export interface Case {
  id: number
  title: string
  category: string
  status: CaseStatus
  created_at: string
  letter_count: number
  next_deadline: string | null
  is_urgent: boolean
  has_missed_deadline: boolean
  // What is still to pay in this folder (unfinished letters), e.g. "55.08"
  open_amount: string | null
}

export interface CaseDetail extends Case {
  letters: Letter[]
}

export interface Dashboard {
  total_cases: number
  urgent: number
  open: number
  waiting: number
  done: number
  open_cases: Case[]
}

export interface CaseInput {
  title: string
  category: string
}

export interface LetterInput {
  case_id: number
  sender: string
  letter_type: string | null
  letter_date: string | null
  reference_number: string | null
  amount: string | null
  deadline: string | null
}

/** What the language model recognized in a letter (POST /api/letters/analyze). */
export interface LetterAnalysis {
  is_official_letter: boolean
  sender: string
  letter_date: string | null
  reference_number: string | null
  other_references: string[]
  amount: number | null
  deadline: string | null
  deadline_note: string | null
  letter_type: string
  category: string
  case_title: string
  // Added by the backend (F7): the folder it probably belongs to, and why
  suggested_case: { case_id: number; case_title: string; reason: string } | null
  // Added by the backend: a saved letter that is probably the same one
  duplicate: { letter_id: number; case_id: number; case_title: string } | null
}
/** One earlier message, sent along so follow-up questions work. */
export interface ChatTurn {
  role: 'user' | 'assistant'
  text: string
}

/** Answer of POST /api/chat: text plus the folders it is about. */
export interface ChatReply {
  answer: string
  cases: Case[]
}