import { AlertCircle } from 'lucide-react'
import { useEffect, useState } from 'react'
import { ApiError, compare } from '../api'
import { MEASURE_INFO, MEASURE_ORDER } from '../measures'
import type { CompareResponse, Measure, QueryPayload } from '../types'
import { PhotoFrame } from './PhotoFrame'

const TOP = 10
const STAGES = [
  { key: 'retrieval_ms', label: 'Find candidates', fill: 'bg-navy' },
  { key: 'verification_ms', label: 'Check exact', fill: 'bg-mark' },
  { key: 'scoring_ms', label: 'Score and rank', fill: 'bg-buff-ink' },
] as const

const ms = (n: number) => (n >= 1000 ? `${(n / 1000).toFixed(2)} s` : `${Math.round(n)} ms`)

function Dots({ filled }: { filled: number }) {
  return (
    <span className="flex gap-0.5" aria-hidden>
      {[0, 1, 2].map((k) => (
        <i
          key={k}
          className={`h-2 w-2 rounded-full border-[1.5px] border-ink ${k < filled ? 'bg-ink' : 'bg-transparent'}`}
        />
      ))}
    </span>
  )
}

const tagFor = (n: number) => (n === 3 ? 'in all 3 lists' : n === 2 ? 'in 2 of 3' : 'only here')

export function CompareView({ payload, onOpenPhoto }: { payload: QueryPayload; onOpenPhoto?: (id: number) => void }) {
  const [data, setData] = useState<CompareResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const ctl = new AbortController()
    setData(null)
    setError(null)
    compare(payload, TOP, ctl.signal)
      .then(setData)
      .catch((e) => {
        if (e instanceof DOMException && e.name === 'AbortError') return
        setError(e instanceof ApiError ? e.message : 'Could not compare the measures. Try again.')
      })
    return () => ctl.abort()
  }, [payload, attempt])

  if (error) {
    return (
      <div role="alert" className="flex gap-3 rounded-lg border border-fault/40 bg-white px-4 py-3 text-sm">
        <AlertCircle size={18} className="mt-0.5 shrink-0 text-fault" aria-hidden />
        <div>
          <p className="font-semibold text-fault">The comparison did not run</p>
          <p className="mt-0.5 text-ink-soft">{error}</p>
          <button
            type="button"
            onClick={() => setAttempt((n) => n + 1)}
            className="mt-2 min-h-10 rounded-md border border-shallow-edge px-3 text-sm font-semibold text-mark hover:bg-mark-tint active:bg-mark-tint/70"
          >
            Try again
          </button>
        </div>
      </div>
    )
  }

  if (!data) {
    return (
      <div aria-busy className="grid gap-4 lg:grid-cols-3" aria-label="Comparing measures">
        {MEASURE_ORDER.map((m) => (
          <div key={m} className="sweep relative h-80 overflow-hidden rounded-xl bg-shallow" aria-hidden />
        ))}
        <p className="sr-only" role="status">
          Comparing the three measures
        </p>
      </div>
    )
  }

  const lists = MEASURE_ORDER.map((m) => ({ m, res: data[m] }))
  const seen = new Map<number, number>()
  for (const { res } of lists) for (const r of res.results.slice(0, TOP)) seen.set(r.image_id, (seen.get(r.image_id) ?? 0) + 1)
  const unique = seen.size
  const all3 = [...seen.values()].filter((n) => n === 3).length
  const slowest = Math.max(1, ...lists.map(({ res }) => res.metrics?.total_ms ?? 0))
  const warned = lists.find(({ res }) => res.warnings.length > 0)

  if (warned) {
    return <p className="max-w-lg text-base leading-relaxed text-ink-soft">No search was run, so there is nothing to compare. Fix the unknown word first.</p>
  }
  if (unique === 0) {
    return <p className="max-w-lg text-base leading-relaxed text-ink-soft">No photo has any of these objects, so the measures have nothing to compare.</p>
  }

  return (
    <section aria-labelledby="compare-title" className="space-y-5">
      <div>
        <h2 id="compare-title" className="max-w-2xl text-2xl font-semibold leading-snug">
          <span className="border-b-[3px] border-ink">
            {all3} of {unique} photos
          </span>{' '}
          appear in all three top-{TOP} lists.
        </h2>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-ink-soft">
          The numbers describe work done, which is how many photos each measure looked at and how long it took. They say
          nothing about accuracy.
        </p>
        <ul className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink-soft">
          {[3, 2, 1].map((n) => (
            <li key={n} className="flex items-center gap-1.5">
              <Dots filled={n} />
              {tagFor(n)}
            </li>
          ))}
        </ul>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {lists.map(({ m, res }) => {
          const metrics = res.metrics
          const info = MEASURE_INFO[m as Measure]
          return (
            <article key={m} className="flex flex-col overflow-hidden rounded-xl border border-shallow-edge bg-white shadow-raised">
              <header className="border-b border-line px-4 pb-3 pt-4">
                <h3 className="text-xl font-semibold">{info.name}</h3>
                <p className="mt-1 min-h-[2.5rem] text-sm leading-snug text-ink-soft">{info.short}</p>
              </header>

              {metrics && (
                <>
                  <dl className="tabular grid grid-cols-2 gap-3 border-b border-line px-4 py-3">
                    <div>
                      <dt className="text-xs text-ink-soft">Exact matches</dt>
                      <dd className="font-serif text-2xl">{metrics.exact_count.toLocaleString()}</dd>
                    </div>
                    <div>
                      <dt className="text-xs text-ink-soft">Photos considered</dt>
                      <dd className="font-serif text-2xl">{metrics.candidates.toLocaleString()}</dd>
                    </div>
                  </dl>

                  <div className="tabular space-y-2 border-b border-line px-4 py-3">
                    <p className="flex justify-between text-sm">
                      <span className="text-ink-soft">Time</span>
                      <b>{ms(metrics.total_ms)} total</b>
                    </p>
                    <div className="flex h-2.5 overflow-hidden rounded-full bg-shallow" aria-hidden>
                      {STAGES.map((s) => (
                        <span key={s.key} className={s.fill} style={{ width: `${(metrics[s.key] / slowest) * 100}%` }} />
                      ))}
                    </div>
                    <ul className="grid grid-cols-3 gap-1.5 text-xs text-ink-soft">
                      {STAGES.map((s) => (
                        <li key={s.key}>
                          <span className="flex items-center gap-1">
                            <i className={`h-2 w-2 shrink-0 rounded-sm ${s.fill}`} aria-hidden />
                            {s.label}
                          </span>
                          <b className="block text-ink">{ms(metrics[s.key])}</b>
                        </li>
                      ))}
                    </ul>
                    <p className="text-xs text-ink-soft">Bars are scaled to the slowest measure ({ms(slowest)}).</p>
                  </div>
                </>
              )}

              <div className="px-4 pb-4 pt-3">
                <h4 className="text-sm font-semibold text-ink-soft">Top {TOP}</h4>
                <ol className="mt-1.5 space-y-1">
                  {res.results.slice(0, TOP).map((r, i) => {
                    const n = seen.get(r.image_id) ?? 1
                    const row = (
                      <>
                        <span className="tabular w-5 shrink-0 text-right text-xs text-ink-soft">{i + 1}</span>
                        <PhotoFrame url={r.url} available={r.available} alt="" className="h-11 w-16 shrink-0 rounded-md" />
                        <span className="flex min-w-0 flex-1 flex-col items-start gap-0.5 text-left">
                          <span className="tabular text-sm text-ink-soft">{r.image_id}</span>
                          <span className={`flex items-center gap-1.5 whitespace-nowrap text-xs text-ink ${n === 1 ? 'font-bold' : 'font-medium'}`}>
                            <Dots filled={n} />
                            {tagFor(n)}
                          </span>
                        </span>
                      </>
                    )
                    return (
                      <li key={r.image_id}>
                        {onOpenPhoto ? (
                          <button
                            type="button"
                            onClick={() => onOpenPhoto(r.image_id)}
                            className="flex min-h-11 w-full items-center gap-3 rounded-md transition-colors hover:bg-shallow/60 active:bg-shallow"
                          >
                            {row}
                          </button>
                        ) : (
                          <div className="flex min-h-11 items-center gap-3">{row}</div>
                        )}
                      </li>
                    )
                  })}
                </ol>
              </div>
            </article>
          )
        })}
      </div>
    </section>
  )
}
