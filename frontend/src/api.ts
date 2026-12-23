export type Dataset = 'demo' | 'live'

export interface SecurityEvent {
  id: number
  timestamp: string
  source: string
  event_type: string
  username: string | null
  source_ip: string | null
  host: string | null
  message: string
}

export interface EventPage {
  total: number
  items: SecurityEvent[]
}

export interface Summary {
  total_events: number
  failed_logins: number
  successful_logins: number
  unique_source_ips: number
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init)
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail ?? `Request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}
