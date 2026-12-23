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

export type Severity = 'critical' | 'high' | 'medium' | 'low'
export type Status = 'new' | 'investigating' | 'resolved' | 'false_positive'
export const STATUSES: Status[] = ['new', 'investigating', 'resolved', 'false_positive']

export interface Alert {
  id: number
  rule_id: string
  rule_name: string
  mitre: string
  severity: Severity
  status: Status
  title: string
  description: string
  source_ip: string | null
  username: string | null
  host: string | null
  first_seen: string
  last_seen: string
  event_count: number
}

export interface AlertPage {
  total: number
  items: Alert[]
}

export interface HourBucket {
  hour: string
  failed: number
  success: number
}

export interface Overview {
  total_events: number
  open_alerts: number
  by_severity: Record<Severity, number>
  timeline: HourBucket[]
  top_sources: { source_ip: string; failed: number; open_alerts: number }[]
}
