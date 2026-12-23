import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { INCIDENT_STATUSES, post, type IncidentDetail, type IncidentStatus } from '../api'
import { AlertTable } from '../components/AlertTable'
import { SeverityBadge } from '../components/badges'
import { SummaryPanel } from '../components/SummaryPanel'
import { ErrorNote, Panel } from '../components/ui'
import { formatTime } from '../format'
import { useApi } from '../useApi'

const KIND_TONE = { alert: 'text-high', note: 'text-accent', system: 'text-muted' }

export function IncidentPage() {
  const { id } = useParams()
  const incident = useApi<IncidentDetail>(`/incidents/${id}`, 10_000)
  const [note, setNote] = useState('')
  const [resolution, setResolution] = useState('')
  const [closing, setClosing] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const data = incident.data

  if (incident.error) return <ErrorNote message={incident.error} />
  if (!data) return <p className="text-muted">Loading…</p>

  async function save(path: string, body: unknown, method: string, done: () => void) {
    try {
      await post(path, body, method)
      setFailure(null)
      done()
      incident.reload()
    } catch (error) {
      setFailure((error as Error).message)
    }
  }

  function changeStatus(status: IncidentStatus) {
    // Closing asks for a resolution first.
    if (status === 'closed') setClosing(true)
    else save(`/incidents/${id}`, { status }, 'PATCH', () => setClosing(false))
  }

  const field = 'w-full rounded-md border border-line bg-raised px-3 py-2 text-sm'
  const button = 'rounded-md bg-accent px-3 py-1.5 text-sm font-semibold text-base disabled:opacity-40'
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4">
      <div>
        <Link to="/incidents" className="text-sm text-accent">
          ← Incidents
        </Link>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <SeverityBadge severity={data.severity} />
          <h1 className="text-xl font-semibold">
            #{data.id} {data.title}
          </h1>
          <label className="ml-auto flex items-center gap-2 text-sm">
            <span className="text-muted">Status</span>
            <select
              value={data.status}
              onChange={(e) => changeStatus(e.target.value as IncidentStatus)}
              className="rounded-md border border-line bg-raised px-2 py-1.5 capitalize"
            >
              {INCIDENT_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {failure && <ErrorNote message={failure} />}

      {closing && data.status !== 'closed' && (
        <Panel title="Close incident">
          <form
            className="space-y-2 p-4"
            onSubmit={(e) => {
              e.preventDefault()
              save(`/incidents/${id}`, { status: 'closed', resolution }, 'PATCH', () => {
                setClosing(false)
                setResolution('')
              })
            }}
          >
            <textarea
              aria-label="How was it resolved?"
              placeholder="How was it resolved?"
              value={resolution}
              maxLength={4000}
              onChange={(e) => setResolution(e.target.value)}
              className={field}
              rows={3}
            />
            <div className="flex gap-3">
              <button type="submit" disabled={!resolution.trim()} className={button}>
                Close incident
              </button>
              <button type="button" onClick={() => setClosing(false)} className="text-sm text-muted">
                Cancel
              </button>
            </div>
          </form>
        </Panel>
      )}

      <SummaryPanel
        path={`/incidents/${data.id}/summary`}
        onSave={(text) => save(`/incidents/${id}/notes`, { body: text.slice(0, 4000) }, 'POST', () => {})}
      />

      <Panel title="Linked alerts">
        <AlertTable alerts={data.alerts} />
      </Panel>

      <Panel title="Timeline">
        <ol className="space-y-3 p-4 text-sm">
          {data.timeline.map((entry, index) => (
            <li key={index} className="grid gap-1 sm:grid-cols-[9rem_4rem_1fr]">
              <span className="font-mono text-xs text-muted">{formatTime(entry.time)}</span>
              <span className={`text-xs uppercase ${KIND_TONE[entry.kind]}`}>{entry.kind}</span>
              <span className="whitespace-pre-wrap break-words">{entry.text}</span>
            </li>
          ))}
        </ol>
        <form
          className="space-y-2 border-t border-line p-4"
          onSubmit={(e) => {
            e.preventDefault()
            save(`/incidents/${id}/notes`, { body: note }, 'POST', () => setNote(''))
          }}
        >
          <textarea
            aria-label="Add a note"
            placeholder="Add a note: what you checked, what you found"
            value={note}
            maxLength={4000}
            onChange={(e) => setNote(e.target.value)}
            className={field}
            rows={3}
          />
          <button type="submit" disabled={!note.trim()} className={button}>
            Add note
          </button>
        </form>
      </Panel>
    </div>
  )
}
