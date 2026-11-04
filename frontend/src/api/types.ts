export type CaseStatus = 'open' | 'waiting' | 'done'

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