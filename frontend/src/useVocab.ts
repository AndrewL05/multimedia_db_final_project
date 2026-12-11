import { useEffect, useState } from 'react'
import { vocab } from './api'

const cache = new Map<string, string[]>()

/** Suggestions for a typed prefix, debounced. An exact match is moved to the top. */
export function useVocab(
  kind: 'label' | 'predicate',
  text: string,
  enabled: boolean,
): { terms: string[]; loaded: boolean } {
  const query = text.trim().toLowerCase()
  const key = `${kind}:${query}`
  const [fetched, setFetched] = useState<{ key: string; terms: string[] }>({ key: '', terms: [] })

  useEffect(() => {
    if (!enabled || cache.has(key)) return
    const ctl = new AbortController()
    const timer = setTimeout(() => {
      vocab(kind, query, ctl.signal)
        .then((terms) => {
          cache.set(key, terms)
          setFetched({ key, terms })
        })
        .catch(() => {})
    }, 120)
    return () => {
      clearTimeout(timer)
      ctl.abort()
    }
  }, [kind, query, key, enabled])

  const found = cache.get(key) ?? (fetched.key === key ? fetched.terms : undefined)
  const terms = found ?? []
  const exact = terms.indexOf(query)
  return { terms: exact > 0 ? [query, ...terms.filter((_, i) => i !== exact)] : terms, loaded: found !== undefined }
}
