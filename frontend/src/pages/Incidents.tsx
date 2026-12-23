import { Link } from 'react-router-dom'
import type { Dataset, Incident } from '../api'
import { SeverityBadge } from '../components/badges'
import { ErrorNote, Panel } from '../components/ui'
import { formatTime } from '../format'
import { useApi } from '../useApi'

export function Incidents({ dataset }: { dataset: Dataset }) {
  const incidents = useApi<Incident[]>(`/incidents?dataset=${dataset}`, 10_000)
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4">
      {incidents.error && <ErrorNote message={incidents.error} />}
      <Panel title="Incidents">
        <ul className="divide-y divide-line">
          {incidents.data?.map((i) => (
            <li key={i.id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
              <SeverityBadge severity={i.severity} />
              <Link to={`/incidents/${i.id}`} className="font-medium hover:text-accent">
                #{i.id} {i.title}
              </Link>
              <span className="ml-auto capitalize text-muted">{i.status}</span>
              <span className="font-mono text-xs text-muted">{formatTime(i.updated_at)}</span>
            </li>
          ))}
        </ul>
        {incidents.data?.length === 0 && (
          <p className="px-4 py-8 text-center text-sm text-muted">No incidents yet. Open one from an alert.</p>
        )}
      </Panel>
    </div>
  )
}
