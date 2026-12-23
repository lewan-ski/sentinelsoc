import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { STATUSES, post, type AlertDetail, type Incident, type IncidentDetail, type Status } from '../api'
import { SeverityBadge } from '../components/badges'
import { EvidenceTable } from '../components/EvidenceTable'
import { IpLink } from '../components/IpLink'
import { SummaryPanel } from '../components/SummaryPanel'
import { ErrorNote, Panel } from '../components/ui'
import { formatTime } from '../format'
import { useApi } from '../useApi'

export function AlertPage() {
  const { id } = useParams()
  const alert = useApi<AlertDetail>(`/alerts/${id}`, 10_000)
  const data = alert.data

  if (alert.error) return <ErrorNote message={alert.error} />
  if (!data) return <p className="text-muted">Loading…</p>

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4">
      <div>
        <Link to="/alerts" className="text-sm text-accent">
          ← Alerts
        </Link>
        <h1 className="mt-1 flex flex-wrap items-center gap-3 text-xl font-semibold">
          <SeverityBadge severity={data.severity} /> {data.title}
        </h1>
        <p className="mt-1 text-sm text-muted">{data.description}</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Details">
          <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2 p-4 text-sm">
            <dt className="text-muted">Rule</dt>
            <dd>
              {data.rule_id} · {data.rule_name}
            </dd>
            <dt className="text-muted">MITRE ATT&CK</dt>
            <dd className="font-mono text-xs">{data.mitre}</dd>
            <dt className="text-muted">Source IP</dt>
            <dd className="font-mono text-xs">
              <IpLink ip={data.source_ip} />
            </dd>
            <dt className="text-muted">Account</dt>
            <dd>{data.username ?? '–'}</dd>
            <dt className="text-muted">Host</dt>
            <dd>{data.host ?? 'several'}</dd>
            <dt className="text-muted">Activity</dt>
            <dd>
              {formatTime(data.first_seen)} to {formatTime(data.last_seen)}
            </dd>
          </dl>
        </Panel>
        <Triage alert={data} onChange={alert.reload} />
      </div>

      <SummaryPanel path={`/alerts/${data.id}/summary`} />

      <Panel title={`Evidence (${data.events.length} events)`}>
        <EvidenceTable events={data.events} />
      </Panel>
    </div>
  )
}

function Triage({ alert, onChange }: { alert: AlertDetail; onChange: () => void }) {
  const navigate = useNavigate()
  const incidents = useApi<Incident[]>(`/incidents?dataset=${alert.dataset}`)
  const [title, setTitle] = useState(alert.title)
  const [target, setTarget] = useState('')
  const [failure, setFailure] = useState<string | null>(null)
  const open = incidents.data?.filter((i) => i.status !== 'closed') ?? []

  async function run(action: () => Promise<void>) {
    try {
      await action()
      setFailure(null)
    } catch (error) {
      setFailure((error as Error).message)
    }
  }

  const field = 'rounded-md border border-line bg-raised px-3 py-1.5'
  const button = 'rounded-md bg-accent px-3 py-1.5 font-semibold text-base disabled:opacity-40'
  return (
    <Panel title="Triage">
      <div className="space-y-4 p-4 text-sm">
        {failure && <ErrorNote message={failure} />}
        <label className="flex items-center gap-3">
          <span className="text-muted">Status</span>
          <select
            value={alert.status}
            onChange={(e) =>
              run(async () => {
                await post(`/alerts/${alert.id}`, { status: e.target.value as Status }, 'PATCH')
                onChange()
              })
            }
            className={`${field} capitalize`}
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s.replace('_', ' ')}
              </option>
            ))}
          </select>
        </label>

        {alert.incident_id ? (
          <p>
            Part of{' '}
            <Link to={`/incidents/${alert.incident_id}`} className="text-accent underline">
              incident #{alert.incident_id}
            </Link>
          </p>
        ) : (
          <>
            <form
              className="flex flex-wrap gap-2"
              onSubmit={(e) => {
                e.preventDefault()
                run(async () => {
                  const made = await post<IncidentDetail>('/incidents', { title, alert_ids: [alert.id] })
                  navigate(`/incidents/${made.id}`)
                })
              }}
            >
              <input
                aria-label="Incident title"
                value={title}
                maxLength={200}
                onChange={(e) => setTitle(e.target.value)}
                className={`${field} min-w-0 flex-1`}
              />
              <button type="submit" disabled={!title.trim()} className={button}>
                Open incident
              </button>
            </form>
            {open.length > 0 && (
              <div className="flex flex-wrap gap-2">
                <select
                  aria-label="Existing incident"
                  value={target}
                  onChange={(e) => setTarget(e.target.value)}
                  className={`${field} min-w-0 flex-1`}
                >
                  <option value="">Or add to an open incident…</option>
                  {open.map((i) => (
                    <option key={i.id} value={i.id}>
                      #{i.id} {i.title}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={!target}
                  className={button}
                  onClick={() =>
                    run(async () => {
                      await post(`/incidents/${target}/alerts`, { alert_id: alert.id })
                      navigate(`/incidents/${target}`)
                    })
                  }
                >
                  Add
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </Panel>
  )
}
