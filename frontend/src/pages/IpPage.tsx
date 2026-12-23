import { useParams } from 'react-router-dom'
import type { Dataset, IpReport } from '../api'
import { AlertTable } from '../components/AlertTable'
import { EvidenceTable } from '../components/EvidenceTable'
import { ErrorNote, Panel, Stat } from '../components/ui'
import { formatTime } from '../format'
import { useApi } from '../useApi'

function Chips({ items }: { items: { key: string; label: string; extra?: string }[] }) {
  return (
    <ul className="flex flex-wrap gap-2 p-4 text-sm">
      {items.map((item) => (
        <li key={item.key} className="rounded-md border border-line bg-raised px-2 py-1">
          {item.label} {item.extra && <span className="text-muted">{item.extra}</span>}
        </li>
      ))}
    </ul>
  )
}

export function IpPage({ dataset }: { dataset: Dataset }) {
  const { ip = '' } = useParams()
  const report = useApi<IpReport>(`/ips/${encodeURIComponent(ip)}?dataset=${dataset}`, 10_000)
  const data = report.data

  if (report.error) return <ErrorNote message={report.error} />
  if (!data) return <p className="text-muted">Loading…</p>

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4">
      <div>
        <h1 className="font-mono text-xl font-semibold">{data.ip}</h1>
        <p className="text-sm text-muted">
          {data.classification}
          {data.first_seen && data.last_seen && ` · seen ${formatTime(data.first_seen)} to ${formatTime(data.last_seen)}`}
        </p>
        <p className="text-xs text-muted">From stored events only. No external reputation lookup is made.</p>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Events" value={data.total_events} />
        <Stat label="Failed logins" value={data.failed_logins} tone="text-high" />
        <Stat label="Successful logins" value={data.successful_logins} tone="text-ok" />
        <Stat label="Accounts tried" value={data.usernames.length} tone="text-accent" />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Accounts">
          <Chips items={data.usernames.map((u) => ({ key: u.name, label: u.name, extra: `×${u.count}` }))} />
        </Panel>
        <Panel title="Hosts">
          <Chips items={data.hosts.map((h) => ({ key: h, label: h }))} />
        </Panel>
      </div>

      <Panel title="Alerts for this address">
        <AlertTable alerts={data.alerts} />
        {data.alerts.length === 0 && <p className="px-4 py-6 text-center text-sm text-muted">No alerts.</p>}
      </Panel>

      <Panel title="Latest events (up to 50)">
        <EvidenceTable events={data.events} />
      </Panel>
    </div>
  )
}
