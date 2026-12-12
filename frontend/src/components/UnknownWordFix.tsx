import { useEffect, useState } from 'react'
import { vocab } from '../api'

interface Unknown {
  word: string
  kind: 'label' | 'predicate'
}

const parse = (w: string): Unknown | null => {
  const m = /'(.+)'$/.exec(w)
  if (!m) return null
  return { word: m[1], kind: w.includes('relationship') ? 'predicate' : 'label' }
}

/** Closest known words for each unknown word, found by trying shorter and shorter starts of it. */
async function suggest(u: Unknown, signal: AbortSignal): Promise<string[]> {
  const lower = u.word.toLowerCase()
  for (let n = lower.length; n >= Math.min(3, lower.length); n--) {
    const terms = (await vocab(u.kind, lower.slice(0, n), signal)).filter((t) => t !== lower)
    if (terms.length) return terms.slice(0, 4)
  }
  return []
}

export function UnknownWordFix({ warnings, onFix }: { warnings: string[]; onFix: (from: string, to: string) => void }) {
  const [found, setFound] = useState<{ u: Unknown; terms: string[] }[]>([])

  useEffect(() => {
    const ctl = new AbortController()
    const unknown = warnings.map(parse).filter((u): u is Unknown => u !== null)
    Promise.all(unknown.map(async (u) => ({ u, terms: await suggest(u, ctl.signal) })))
      .then(setFound)
      .catch(() => {})
    return () => ctl.abort()
  }, [warnings])

  const withTerms = found.filter((f) => f.terms.length > 0)
  if (withTerms.length === 0) return <p className="mt-1">Pick a word from the suggestions in the query builder.</p>
  return (
    <div className="mt-2 space-y-2">
      {withTerms.map(({ u, terms }) => (
        <div key={`${u.kind}:${u.word}`}>
          <p>Use one of these instead of “{u.word}”:</p>
          <div className="mt-1 flex flex-wrap gap-2">
            {terms.map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => onFix(u.word.toLowerCase(), t)}
                className="min-h-10 rounded-full border border-buff-ink/30 bg-white px-3.5 text-sm font-medium text-ink transition-colors hover:border-ink active:bg-shallow"
              >
                {t}
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
