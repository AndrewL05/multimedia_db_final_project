import { useEffect, useState } from 'react'
import { search } from './api'
import { EXAMPLES } from './examples'
import { buildPayload } from './query'

const cache = new Map<string, string | null>()

/** One real exact-match photo per example, looked up one at a time so the server is not flooded. */
export function useExampleThumbs(): Record<string, string | null> {
  const [thumbs, setThumbs] = useState<Record<string, string | null>>(() => Object.fromEntries(cache))

  useEffect(() => {
    const ctl = new AbortController()
    ;(async () => {
      for (const ex of EXAMPLES) {
        if (cache.has(ex.text)) continue
        try {
          const res = await search(buildPayload(ex.rows), 'edit', 0, 1, ctl.signal)
          const hit = res.results[0]
          cache.set(ex.text, hit && hit.status === 'exact' && hit.available ? hit.url : null)
        } catch (e) {
          if (e instanceof DOMException && e.name === 'AbortError') return
          cache.set(ex.text, null)
        }
        setThumbs(Object.fromEntries(cache))
      }
    })()
    return () => ctl.abort()
  }, [])

  return thumbs
}
