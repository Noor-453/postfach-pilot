import type {
  Case,
  CaseDetail,
  CaseInput,
  CaseStatus,
  Dashboard,
  Letter,
  LetterInput,
} from './types'

/** Send a request to the backend and return its JSON response. */
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, options)

  if (!response.ok) {
    throw new Error(`Die Anfrage ist fehlgeschlagen (${response.status}).`)
  }

  // 204 means "success, no content", so there is no JSON to read
  if (response.status === 204) {
    return undefined as T
  }

  return response.json() as Promise<T>
}

/** Build the options for a request with a JSON body. */
function jsonOptions(method: 'POST' | 'PATCH', body: unknown): RequestInit {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

export function getDashboard(): Promise<Dashboard> {
  return request<Dashboard>('/dashboard')
}

export function getCases(): Promise<Case[]> {
  return request<Case[]>('/cases')
}

export function getCaseDetail(caseId: number): Promise<CaseDetail> {
  return request<CaseDetail>(`/cases/${caseId}`)
}

export function createCase(data: CaseInput): Promise<Case> {
  return request<Case>('/cases', jsonOptions('POST', data))
}

export async function updateCaseStatus(caseId: number, status: CaseStatus): Promise<void> {
  await request(`/cases/${caseId}`, jsonOptions('PATCH', { status }))
}

export async function deleteCase(caseId: number): Promise<void> {
  await request(`/cases/${caseId}`, { method: 'DELETE' })
}

export function createLetter(data: LetterInput): Promise<Letter> {
  return request<Letter>('/letters', jsonOptions('POST', data))
}

export async function uploadLetterFile(letterId: number, file: File): Promise<void> {
  const body = new FormData()
  body.append('file', file)

  await request(`/letters/${letterId}/file`, { method: 'POST', body })
}

export async function deleteLetter(letterId: number): Promise<void> {
  await request(`/letters/${letterId}`, { method: 'DELETE' })
}

export function getLetterFileUrl(letterId: number): string {
  return `/api/letters/${letterId}/file`
}