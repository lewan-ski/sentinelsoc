import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { HourBucket } from '../api'

// Checked for colour-vision separation and contrast against the panel colour.
const SUCCESS = '#3987e5'
const FAILED = '#d95926'

const hour = (iso: string) => new Date(iso).toLocaleTimeString(undefined, { hour: '2-digit', hour12: false })

export function Timeline({ data }: { data: HourBucket[] }) {
  if (data.length === 0) return <p className="px-4 py-12 text-center text-sm text-muted">No events yet.</p>
  return (
    <div className="p-3">
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} barGap={2}>
          <CartesianGrid stroke="var(--color-line)" vertical={false} />
          <XAxis dataKey="hour" tickFormatter={hour} stroke="var(--color-muted)" fontSize={12} tickLine={false} />
          <YAxis allowDecimals={false} stroke="var(--color-muted)" fontSize={12} width={32} tickLine={false} />
          <Tooltip
            cursor={{ fill: 'var(--color-raised)' }}
            labelFormatter={(value) => `${hour(String(value))}:00`}
            contentStyle={{ background: 'var(--color-panel)', border: '1px solid var(--color-line)', borderRadius: 8 }}
            itemStyle={{ color: 'var(--color-ink)' }}
          />
          <Legend formatter={(value) => <span className="text-ink">{value}</span>} />
          <Bar dataKey="success" name="Successful logins" fill={SUCCESS} radius={[4, 4, 0, 0]} isAnimationActive={false} />
          <Bar dataKey="failed" name="Failed logins" fill={FAILED} radius={[4, 4, 0, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>

      <details className="mt-2 text-sm text-muted">
        <summary className="cursor-pointer">View as table</summary>
        <table className="mt-2 w-full max-w-md text-left">
          <thead>
            <tr>
              <th>Hour</th>
              <th>Successful</th>
              <th>Failed</th>
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {data.map((b) => (
              <tr key={b.hour}>
                <td>{hour(b.hour)}:00</td>
                <td>{b.success}</td>
                <td>{b.failed}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  )
}
