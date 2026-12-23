import { useCallback, useEffect, useState } from 'react'
import { request } from './api'

/** Fetches a path, refetching when it changes and optionally on an interval. */
export function useApi<T>(path: string, intervalMs?: number) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [version, setVersion] = useState(0)
  const reload = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    let cancelled = false
    const load = () =>
      request<T>(path).then(
        (result) => {
          if (!cancelled) {
            setData(result)
            setError(null)
          }
        },
        (failure: Error) => {
          if (!cancelled) setError(failure.message)
        },
      )
    load()
    const timer = intervalMs ? setInterval(load, intervalMs) : undefined
    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [path, intervalMs, version])

  return { data, error, reload }
}
