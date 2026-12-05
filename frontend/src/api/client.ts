import type {
  Case,
  CaseDetail,
  CaseInput,
  CaseStatus,
  ChatReply,
  ChatTurn,
  Dashboard,
  Letter,
  LetterAnalysis,
  LetterInput,
  TokenResponse,
  User,
} from './types'

// The login token (JWT) is kept in the browser's localStorage, so the user
// stays logged in after a reload. Like a key card: every request shows it.
const TOKEN_KEY = 'postfach-pilot-token'

/** Fired when the backend no longer accepts the token (e.g. it expired). */
export const LOGGED_OUT_EVENT = 'postfach-pilot-logged-out'

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function saveToken(token: string): void {
  try {
    localStorage.setItem(TOKEN_KEY, token)
  } catch {
    // Private mode: the login then only lasts until the page is reloaded
  }
}

export function clearToken(): void {
  try {
    localStorage.removeItem(TOKEN_KEY)
  } catch {
    // Nothing stored, nothing to remove
  }
}

/** An error from the backend, with its HTTP status code (e.g. 503). */
export class ApiError extends Error {
  status: number

  constructor(status: number) {
    super(`Die Anfrage ist fehlgeschlagen (${status}).`)
    this.status = status
  }
}

/** Send a request to the backend and return its JSON response. */
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await sendWithToken(path, options)

  if (!response.ok) {
    throw new ApiError(response.status)
  }

  // 204 means "success, no content", so there is no JSON to read
  if (response.status === 204) {
    return undefined as T
  }

  return response.json() as Promise<T>
}

/** Send a request and attach the token, if the user is logged in. */
async function sendWithToken(path: string, options: RequestInit = {}): Promise<Response> {
  const token = getToken()
  const headers = new Headers(options.headers)
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`/api${path}`, { ...options, headers })

  // The token was sent but not accepted (expired or invalid): log out,
  // so the app shows the login page instead of empty error messages.
  if (response.status === 401 && token) {
    clearToken()
    window.dispatchEvent(new Event(LOGGED_OUT_EVENT))
  }

  return response
}

/** Build the options for a request with a JSON body. */
function jsonOptions(method: 'POST' | 'PATCH', body: unknown): RequestInit {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

// --- Login (F1) ---

export function register(email: string, name: string, password: string): Promise<TokenResponse> {
  return request<TokenResponse>('/auth/register', jsonOptions('POST', { email, name, password }))
}

/** The backend expects a form (OAuth2 standard) with the email in "username". */
export function login(email: string, password: string): Promise<TokenResponse> {
  const body = new URLSearchParams({ username: email, password })
  return request<TokenResponse>('/auth/login', { method: 'POST', body })
}

export function getMe(): Promise<User> {
  return request<User>('/auth/me')
}

/** Change the name shown in the app. */
export function updateMe(name: string): Promise<User> {
  return request<User>('/auth/me', jsonOptions('PATCH', { name }))
}

/** Set a new password. A wrong current password gives 400 (not 401, so no logout). */
export async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  await request('/auth/password', jsonOptions('POST', {
    current_password: currentPassword,
    new_password: newPassword,
  }))
}

/** Delete the account with all folders, letters and files. */
export async function deleteAccount(password: string): Promise<void> {
  await request('/auth/delete-account', jsonOptions('POST', { password }))
}

// --- Folders and letters ---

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

/**
 * Ask the assistant a question about the user's own letters (F9).
 * With letterId, the assistant reads that saved letter and explains it (F6).
 */
export function askChat(question: string, history: ChatTurn[], letterId: number | null = null): Promise<ChatReply> {
  return request<ChatReply>('/chat', jsonOptions('POST', { question, history, letter_id: letterId }))
}

/** Let the language model read a letter. Nothing is saved (NF2). */
export function analyzeLetter(file: File): Promise<LetterAnalysis> {
  const body = new FormData()
  body.append('file', file)

  return request<LetterAnalysis>('/letters/analyze', { method: 'POST', body })
}

export async function uploadLetterFile(letterId: number, file: File): Promise<void> {
  const body = new FormData()
  body.append('file', file)

  await request(`/letters/${letterId}/file`, { method: 'POST', body })
}

/** Set one letter to open, waiting or done. */
export async function updateLetterStatus(letterId: number, status: CaseStatus): Promise<void> {
  await request(`/letters/${letterId}`, jsonOptions('PATCH', { status }))
}

export async function deleteLetter(letterId: number): Promise<void> {
  await request(`/letters/${letterId}`, { method: 'DELETE' })
}

/**
 * Open a letter's file in a new tab.
 * A normal link can't send the token, so the file is loaded with fetch first.
 */
export async function openLetterFile(letterId: number): Promise<void> {
  // Open the tab right away: Safari blocks tabs opened after waiting
  const tab = window.open('', '_blank')

  const response = await sendWithToken(`/letters/${letterId}/file`)
  if (!response.ok) {
    tab?.close()
    throw new ApiError(response.status)
  }

  const fileUrl = URL.createObjectURL(await response.blob())
  if (tab) {
    tab.location.href = fileUrl
  } else {
    window.location.href = fileUrl
  }
}