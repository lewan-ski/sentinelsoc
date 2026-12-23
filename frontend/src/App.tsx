import { ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { request, type Dataset } from './api'
import { ErrorNote } from './components/ui'
import { AlertPage } from './pages/AlertPage'
import { Analytics } from './pages/Analytics'
import { Alerts } from './pages/Alerts'
import { Events } from './pages/Events'
import { IncidentPage } from './pages/IncidentPage'
import { Incidents } from './pages/Incidents'
import { IpPage } from './pages/IpPage'
import { Overview } from './pages/Overview'

export default function App() {
  // Remembered for this tab, so reloading a live alert does not show it under the demo banner.
  const [dataset, setDataset] = useState<Dataset>(() =>
    sessionStorage.getItem('dataset') === 'live' ? 'live' : 'demo',
  )
  const location = useLocation()
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [version, setVersion] = useState(0)

  /** A detail page belongs to one dataset, so leave it when the dataset changes or is rebuilt. */
  function leaveDetailPage() {
    const [, section, id] = location.pathname.split('/')
    if (id) navigate(section === 'ips' ? '/' : `/${section}`)
  }

  function choose(next: Dataset) {
    sessionStorage.setItem('dataset', next)
    setDataset(next)
    leaveDetailPage()
  }

  async function loadDemo() {
    setBusy(true)
    setError(null)
    try {
      await request('/demo/reset', { method: 'POST' })
      setVersion((v) => v + 1)
      leaveDetailPage()
    } catch (failure) {
      setError((failure as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-panel">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-4 px-4 py-3">
          <span className="flex items-center gap-2 text-lg font-semibold">
            <ShieldCheck className="text-accent" aria-hidden /> SentinelSOC
          </span>
          <nav aria-label="Main" className="flex flex-wrap gap-1 text-sm">
            {[
              ['/', 'Overview'],
              ['/alerts', 'Alerts'],
              ['/incidents', 'Incidents'],
              ['/events', 'Events'],
              ['/analytics', 'Analytics'],
            ].map(([to, label]) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) => `rounded-md px-3 py-1.5 ${isActive ? 'bg-raised text-ink' : 'text-muted'}`}
              >
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2 text-sm">
            <div role="group" aria-label="Dataset" className="flex overflow-hidden rounded-md border border-line">
              {(['demo', 'live'] as const).map((d) => (
                <button
                  key={d}
                  type="button"
                  aria-pressed={dataset === d}
                  onClick={() => choose(d)}
                  className={`px-3 py-1.5 capitalize ${dataset === d ? 'bg-accent text-base font-semibold' : 'text-muted'}`}
                >
                  {d}
                </button>
              ))}
            </div>
            {dataset === 'demo' && (
              <button
                type="button"
                onClick={loadDemo}
                disabled={busy}
                className="rounded-md border border-line bg-raised px-3 py-1.5 disabled:opacity-50"
              >
                {busy ? 'Loading…' : 'Load demo data'}
              </button>
            )}
          </div>
        </div>
      </header>

      {dataset === 'demo' && (
        <p className="border-b border-medium/30 bg-medium/10 px-4 py-1.5 text-center text-xs text-medium">
          Synthetic demo data. These are not real attacks.
        </p>
      )}

      <main className="mx-auto max-w-7xl space-y-4 px-4 py-6">
        {error && <ErrorNote message={error} />}
        <Routes key={`${dataset}-${version}`}>
          <Route path="/" element={<Overview dataset={dataset} />} />
          <Route path="/alerts" element={<Alerts dataset={dataset} />} />
          <Route path="/alerts/:id" element={<AlertPage />} />
          <Route path="/incidents" element={<Incidents dataset={dataset} />} />
          <Route path="/incidents/:id" element={<IncidentPage />} />
          <Route path="/ips/:ip" element={<IpPage dataset={dataset} />} />
          <Route path="/events" element={<Events dataset={dataset} />} />
          <Route path="/analytics" element={<Analytics dataset={dataset} />} />
        </Routes>
      </main>
    </div>
  )
}
