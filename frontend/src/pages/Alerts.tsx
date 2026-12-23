import { useState } from 'react'
import { STATUSES, request, type AlertPage, type Dataset, type Status } from '../api'
import { AlertTable } from '../components/AlertTable'
import { ErrorNote, Panel } from '../components/ui'
import { useApi } from '../useApi'

const SEVERITIES = ['critical', 'high', 'medium', 'low']

export function Alerts({ dataset }: { dataset: Dataset }) {
  const [severity, setSeverity] = useState('')
  const [status, setStatus] = useState('')
  const [failure, setFailure] = useState<string | null>(null)

  const query = new URLSearchParams({ dataset, limit: '200' })
  if (severity) query.set('severity', severity)
  if (status) query.set('status', status)
  const alerts = useApi<AlertPage>(`/alerts?${query}`, 10_000)

  async function changeStatus(id: number, next: Status) {
    try {
      await request(`/alerts/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: next }),
      })
      setFailure(null)
      alerts.reload()
    } catch (error) {
      setFailure((error as Error).message)
    }
  }

  const select = 'rounded-md border border-line bg-raised px-2 py-1.5 capitalize'
  return (
    <div className="space-y-4">
      {(failure || alerts.error) && <ErrorNote message={failure ?? alerts.error!} />}
      <Panel
        title={`Alert queue (${alerts.data?.total ?? '–'})`}
        action={
          <div className="flex gap-2 text-sm">
            <select aria-label="Severity" value={severity} onChange={(e) => setSeverity(e.target.value)} className={select}>
              <option value="">All severities</option>
              {SEVERITIES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)} className={select}>
              <option value="">All statuses</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s.replace('_', ' ')}
                </option>
              ))}
            </select>
          </div>
        }
      >
        <AlertTable alerts={alerts.data?.items ?? []} onStatus={changeStatus} />
        {alerts.data?.total === 0 && <p className="px-4 py-8 text-center text-sm text-muted">No alerts match.</p>}
      </Panel>
    </div>
  )
}
