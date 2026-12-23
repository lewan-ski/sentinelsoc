import { Link } from 'react-router-dom'
import { STATUSES, type Alert, type Status } from '../api'
import { formatTime } from '../format'
import { SeverityBadge } from './badges'

export function AlertTable({ alerts, onStatus }: { alerts: Alert[]; onStatus?: (id: number, status: Status) => void }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-left text-sm">
        <thead className="text-xs uppercase tracking-wider text-muted">
          <tr>
            {['Severity', 'Alert', 'ATT&CK', 'Events', 'Last seen', 'Status'].map((h) => (
              <th key={h} className="px-4 py-2 font-medium">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {alerts.map((a) => (
            <tr key={a.id} className="hover:bg-raised/60">
              <td className="px-4 py-2">
                <SeverityBadge severity={a.severity} />
              </td>
              <td className="px-4 py-2">
                <Link to={`/alerts/${a.id}`} className="font-medium hover:text-accent">
                  {a.title}
                </Link>
                <p className="text-xs text-muted">{a.description}</p>
              </td>
              <td className="px-4 py-2 font-mono text-xs">{a.mitre}</td>
              <td className="px-4 py-2 tabular-nums">{a.event_count}</td>
              <td className="whitespace-nowrap px-4 py-2 font-mono text-xs">{formatTime(a.last_seen)}</td>
              <td className="px-4 py-2">
                {onStatus ? (
                  <select
                    aria-label={`Status of ${a.title}`}
                    value={a.status}
                    onChange={(e) => onStatus(a.id, e.target.value as Status)}
                    className="rounded-md border border-line bg-raised px-2 py-1 capitalize"
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {s.replace('_', ' ')}
                      </option>
                    ))}
                  </select>
                ) : (
                  <span className="capitalize text-muted">{a.status.replace('_', ' ')}</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
