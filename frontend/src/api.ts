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

export type IncidentStatus = 'open' | 'investigating' | 'contained' | 'closed'
export const INCIDENT_STATUSES: IncidentStatus[] = ['open', 'investigating', 'contained', 'closed']

export interface AlertDetail extends Alert {
  dataset: Dataset
  events: SecurityEvent[]
  incident_id: number | null
}

export interface Incident {
  id: number
  dataset: Dataset
  title: string
  severity: Severity
  status: IncidentStatus
  created_at: string
  updated_at: string
  closed_at: string | null
}

export interface IncidentDetail extends Incident {
  alerts: Alert[]
  timeline: { time: string; kind: 'alert' | 'note' | 'system'; text: string }[]
}

export interface IpReport {
  ip: string
  classification: string
  total_events: number
  failed_logins: number
  successful_logins: number
  first_seen: string | null
  last_seen: string | null
  usernames: { name: string; count: number }[]
  hosts: string[]
  alerts: Alert[]
  events: SecurityEvent[]
}

export const post = <T>(path: string, body: unknown, method = 'POST') =>
  request<T>(path, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export interface Analytics {
  total_alerts: number
  false_positive_rate: number
  closed_incidents: number
  mean_minutes_to_close: number | null
  by_rule: { name: string; count: number }[]
  by_technique: { name: string; count: number }[]
  by_status: { name: string; count: number }[]
  targeted_accounts: { name: string; count: number }[]
}

export interface SummaryResult {
  source: 'ai' | 'rules'
  model: string | null
  text: string
  warnings: string[]
}
