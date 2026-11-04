import type { Dashboard } from './types'

/** Send a request to the backend and return its JSON response. */
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, options)

  if (!response.ok) {
    throw new Error(`Die Anfrage ist fehlgeschlagen (${response.status}).`)
  }

  return response.json() as Promise<T>
}

export function getDashboard(): Promise<Dashboard> {
  return request<Dashboard>('/dashboard')
}