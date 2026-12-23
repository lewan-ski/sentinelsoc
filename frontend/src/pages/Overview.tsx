import { Link } from 'react-router-dom'
import type { AlertPage, Dataset, Overview as Data } from '../api'
import { AlertTable } from '../components/AlertTable'
import { Timeline } from '../components/Timeline'
import { ErrorNote, Panel, Stat } from '../components/ui'
import { useApi } from '../useApi'

export function Overview({ dataset }: { dataset: Dataset }) {
  const overview = useApi<Data>(`/overview?dataset=${dataset}`, 10_000)
  const alerts = useApi<AlertPage>(`/alerts?dataset=${dataset}&limit=5`, 10_000)
  const data = overview.data
  const most = Math.max(1, ...(data?.top_sources.map((s) => s.failed) ?? []))

  return (
    <div className="space-y-4">
      {(overview.error || alerts.error) && <ErrorNote message={overview.error ?? alerts.error!} />}

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Stat label="Open alerts" value={data?.open_alerts ?? '–'} />
        <Stat label="Critical" value={data?.by_severity.critical ?? '–'} tone="text-critical" />
        <Stat label="High" value={data?.by_severity.high ?? '–'} tone="text-high" />
        <Stat label="Medium" value={data?.by_severity.medium ?? '–'} tone="text-medium" />
        <Stat label="Events" value={data?.total_events ?? '–'} tone="text-accent" />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="min-w-0 lg:col-span-2">
          <Panel title="Logins, last 24 hours of data">
            <Timeline data={data?.timeline ?? []} />
          </Panel>
        </div>
        <Panel title="Top failing source IPs">
          <ul className="space-y-3 p-4 text-sm">
            {data?.top_sources.map((s) => (
              <li key={s.source_ip}>
                <div className="flex justify-between gap-2">
                  <Link to={`/ips/${s.source_ip}`} className="font-mono text-xs hover:text-accent">
                    {s.source_ip}
                  </Link>
                  <span className="tabular-nums text-muted">
                    {s.failed} failed{s.open_alerts > 0 && ` · ${s.open_alerts} open`}
                  </span>
                </div>
                <div className="mt-1 h-1.5 rounded-full bg-raised">
                  <div className="h-full rounded-full bg-[#d95926]" style={{ width: `${(s.failed / most) * 100}%` }} />
                </div>
              </li>
            ))}
            {data?.top_sources.length === 0 && <li className="text-muted">No failed logins.</li>}
          </ul>
        </Panel>
      </div>

      <Panel
        title="Needs attention first"
        action={
          <Link to="/alerts" className="text-sm text-accent">
            All alerts
          </Link>
        }
      >
        <AlertTable alerts={alerts.data?.items ?? []} />
        {alerts.data?.total === 0 && <p className="px-4 py-8 text-center text-sm text-muted">No alerts.</p>}
      </Panel>
    </div>
  )
}
