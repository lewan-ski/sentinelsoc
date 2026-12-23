import type { SecurityEvent } from '../api'
import { formatTime } from '../format'
import { IpLink } from './IpLink'

export function EvidenceTable({ events }: { events: SecurityEvent[] }) {
  return (
    <div className="max-h-96 overflow-auto">
      <table className="w-full min-w-[640px] text-left text-sm">
        <thead className="sticky top-0 bg-panel text-xs uppercase tracking-wider text-muted">
          <tr>
            {['ID', 'Time', 'Type', 'User', 'Source IP', 'Host', 'Message'].map((h) => (
              <th key={h} className="px-4 py-2 font-medium">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {events.map((e) => (
            <tr key={e.id}>
              <td className="px-4 py-1.5 font-mono text-xs text-muted">E{e.id}</td>
              <td className="whitespace-nowrap px-4 py-1.5 font-mono text-xs">{formatTime(e.timestamp)}</td>
              <td className={`px-4 py-1.5 ${e.event_type === 'login_failed' ? 'text-high' : ''}`}>
                {e.event_type.replaceAll('_', ' ')}
              </td>
              <td className="px-4 py-1.5">{e.username ?? '–'}</td>
              <td className="px-4 py-1.5 font-mono text-xs">
                <IpLink ip={e.source_ip} />
              </td>
              <td className="px-4 py-1.5">{e.host ?? '–'}</td>
              <td className="px-4 py-1.5 text-muted">{e.message}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
