import type { Analytics as Data, Dataset } from '../api'
import { ErrorNote, Panel, Stat } from '../components/ui'
import { useApi } from '../useApi'

/** One-colour ranked bars. Each row is labelled and numbered, so colour carries no meaning. */
function Ranked({ title, rows }: { title: string; rows: { name: string; count: number }[] }) {
  const most = Math.max(1, ...rows.map((r) => r.count))
  return (
    <Panel title={title}>
      <ul className="space-y-3 p-4 text-sm">
        {rows.map((r) => (
          <li key={r.name}>
            <div className="flex justify-between gap-3">
              <span>{r.name.replaceAll('_', ' ')}</span>
              <span className="tabular-nums text-muted">{r.count}</span>
            </div>
            <div className="mt-1 h-1.5 rounded-full bg-raised">
              <div className="h-full rounded-full bg-[#3987e5]" style={{ width: `${(r.count / most) * 100}%` }} />
            </div>
          </li>
        ))}
        {rows.length === 0 && <li className="text-muted">Nothing yet.</li>}
      </ul>
    </Panel>
  )
}

export function Analytics({ dataset }: { dataset: Dataset }) {
  const analytics = useApi<Data>(`/analytics?dataset=${dataset}`, 10_000)
  const data = analytics.data
  const minutes = data?.mean_minutes_to_close

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4">
      {analytics.error && <ErrorNote message={analytics.error} />}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Alerts" value={data?.total_alerts ?? '–'} />
        <Stat label="False positive rate" value={data ? `${Math.round(data.false_positive_rate * 100)}%` : '–'} />
        <Stat label="Incidents closed" value={data?.closed_incidents ?? '–'} tone="text-ok" />
        <Stat
          label="Mean time to close"
          value={minutes == null ? '–' : minutes < 1 ? '< 1 min' : minutes < 60 ? `${Math.round(minutes)} min` : `${(minutes / 60).toFixed(1)} h`}
          tone="text-accent"
        />
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Ranked title="Alerts by rule" rows={data?.by_rule ?? []} />
        <Ranked title="Alerts by ATT&CK technique" rows={data?.by_technique ?? []} />
        <Ranked title="Alerts by status" rows={data?.by_status ?? []} />
        <Ranked title="Accounts with most failed logins" rows={data?.targeted_accounts ?? []} />
      </div>
    </div>
  )
}
