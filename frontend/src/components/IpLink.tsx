import { Link } from 'react-router-dom'

export function IpLink({ ip }: { ip: string | null }) {
  if (!ip) return <>–</>
  return (
    <Link to={`/ips/${ip}`} className="hover:text-accent hover:underline">
      {ip}
    </Link>
  )
}
