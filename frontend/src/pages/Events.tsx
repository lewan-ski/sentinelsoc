import { useState } from 'react'
import type { Dataset, EventPage, Summary } from '../api'
import { IpLink } from '../components/IpLink'
import { ErrorNote, Panel, Stat } from '../components/ui'
import { formatTime } from '../format'
import { useApi } from '../useApi'

const TYPES = ['login_failed', 'login_success', 'privilege_escalation', 'logout', 'other']
const PAGE = 50

export function Events({ dataset }: { dataset: Dataset }) {
  const [type, setType] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(0)

  const query = new URLSearchParams({ dataset, limit: String(PAGE), offset: String(page * PAGE) })
  if (type) query.set('event_type', type)
  if (search) query.set('search', search)

  const events = useApi<EventPage>(`/events?${query}`, 10_000)
  const summary = useApi<Summary>(`/summary?dataset=${dataset}`, 10_000)
  const total = events.data?.total ?? 0

  return (
    <div className="space-y-4">
      {events.error && <ErrorNote message={events.error} />}

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Events" value={summary.data?.total_events ?? '–'} />
        <Stat label="Failed logins" value={summary.data?.failed_logins ?? '–'} tone="text-high" />
        <Stat label="Successful logins" value={summary.data?.successful_logins ?? '–'} tone="text-ok" />
        <Stat label="Source IPs" value={summary.data?.unique_source_ips ?? '–'} tone="text-accent" />
      </div>

      <Panel
        title="Security events"
        action={
          <div className="flex flex-wrap gap-2 text-sm">
            <input
              aria-label="Search user, IP or host"
              placeholder="Search user, IP, host"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(0)
              }}
              className="rounded-md border border-line bg-raised px-3 py-1.5"
            />
            <select
              aria-label="Event type"
              value={type}
              onChange={(e) => {
                setType(e.target.value)
                setPage(0)
              }}
              className="rounded-md border border-line bg-raised px-2 py-1.5"
            >
              <option value="">All types</option>
              {TYPES.map((t) => (
                <option key={t} value={t}>
                  {t.replaceAll('_', ' ')}
                </option>
              ))}
            </select>
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="text-xs uppercase tracking-wider text-muted">
              <tr>
                {['Time', 'Type', 'User', 'Source IP', 'Host', 'Message'].map((h) => (
                  <th key={h} className="px-4 py-2 font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {events.data?.items.map((e) => (
                <tr key={e.id} className="hover:bg-raised/60">
                  <td className="whitespace-nowrap px-4 py-2 font-mono text-xs">{formatTime(e.timestamp)}</td>
                  <td className={`px-4 py-2 ${e.event_type === 'login_failed' ? 'text-high' : ''}`}>
                    {e.event_type.replaceAll('_', ' ')}
                  </td>
                  <td className="px-4 py-2">{e.username ?? '–'}</td>
                  <td className="px-4 py-2 font-mono text-xs">
                    <IpLink ip={e.source_ip} />
                  </td>
                  <td className="px-4 py-2">{e.host ?? '–'}</td>
                  <td className="px-4 py-2 text-muted">{e.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {total === 0 && !events.error && (
            <p className="px-4 py-8 text-center text-sm text-muted">No events in the {dataset} dataset.</p>
          )}
        </div>

        <footer className="flex items-center justify-between border-t border-line px-4 py-2 text-sm text-muted">
          <span>{total} events</span>
          <span className="flex gap-2">
            <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)} className="disabled:opacity-40">
              Previous
            </button>
            <button
              type="button"
              disabled={(page + 1) * PAGE >= total}
              onClick={() => setPage(page + 1)}
              className="disabled:opacity-40"
            >
              Next
            </button>
          </span>
        </footer>
      </Panel>
    </div>
  )
}
