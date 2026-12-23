import { AlertOctagon, AlertTriangle, CircleAlert, Info } from 'lucide-react'
import type { Severity } from '../api'

// Severity is shown with an icon and a word, never by colour alone.
const STYLES = {
  critical: { icon: AlertOctagon, className: 'border-critical/50 bg-critical/10 text-critical' },
  high: { icon: AlertTriangle, className: 'border-high/50 bg-high/10 text-high' },
  medium: { icon: CircleAlert, className: 'border-medium/50 bg-medium/10 text-medium' },
  low: { icon: Info, className: 'border-low/50 bg-low/10 text-low' },
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  const { icon: Icon, className } = STYLES[severity]
  return (
    <span className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium capitalize ${className}`}>
      <Icon size={13} aria-hidden /> {severity}
    </span>
  )
}
