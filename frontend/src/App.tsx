import { AlertCircle, ArrowDown, Pencil, TriangleAlert } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, search, stats } from './api'
import { Chain } from './components/Chain'
import { CompareView } from './components/CompareView'
import { DetailView } from './components/DetailView'
import { EmptyState } from './components/EmptyState'
import { IncompleteNotice } from './components/IncompleteNotice'
import { MeasureSelect } from './components/MeasureSelect'
import { QueryBuilder } from './components/QueryBuilder'
import { UnknownWordFix } from './components/UnknownWordFix'
import { ResultGrid, SkeletonGrid } from './components/ResultGrid'
import type { Example } from './examples'
import { MEASURE_INFO } from './measures'
import { buildPayload, decodeState, encodeState, payloadEdges } from './query'
import type { Measure, Metrics, QueryPayload, ResultRow, Row } from './types'

const PAGE = 24
const MAX_RESULTS = 1000

type View = 'ranked' | 'compare'
type Phase = 'idle' | 'loading' | 'done' | 'error'

interface Run {
  payload: QueryPayload
  measure: Measure
  key: string
  results: ResultRow[]
  metrics: Metrics | null
  incomplete: string[]
  unexamined: number
  warnings: string[]
}

const blankRow = (): Row => ({ id: 1, src: null, predicate: '', dst: null })

export default function App() {
  const [rows, setRows] = useState<Row[]>([blankRow()])
  const [measure, setMeasure] = useState<Measure>('edit')
  const [phase, setPhase] = useState<Phase>('idle')
  const [run, setRun] = useState<Run | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [moreBusy, setMoreBusy] = useState(false)
  const [open, setOpen] = useState<number | null>(null)
  const [showBuilder, setShowBuilder] = useState(true)
  const [view, setView] = useState<View>('ranked')
  const [compareKey, setCompareKey] = useState<string | null>(null)
  const [photoCount, setPhotoCount] = useState<number | null>(null)
  const ticket = useRef(0)
  const resultsTop = useRef<HTMLDivElement>(null)
  const lastOpened = useRef<number | null>(null)

  const execute = useCallback(async (useRows: Row[], useMeasure: Measure) => {
    const payload = buildPayload(useRows)
    if (payload.edges.length === 0) return
    const mine = ++ticket.current
    setPhase('loading')
    setError(null)
    setOpen(null)
    setShowBuilder(false)
    setView('ranked')
    try {
      const res = await search(payload, useMeasure, 0, PAGE)
      if (mine !== ticket.current) return
      const key = encodeState(useRows, useMeasure)
      history.replaceState(null, '', `#${key}`)
      setRun({
        payload,
        measure: useMeasure,
        key,
        results: res.results,
        metrics: res.metrics,
        incomplete: res.incomplete,
        unexamined: res.unexamined,
        warnings: res.warnings,
      })
      setPhase('done')
      if (!window.matchMedia('(min-width: 1024px)').matches) resultsTop.current?.scrollIntoView({ block: 'start' })
    } catch (e) {
      if (mine !== ticket.current) return
      setError(e instanceof ApiError ? e.message : 'Something went wrong. Try again.')
      setPhase('error')
      setShowBuilder(true)
    }
  }, [])

  useEffect(() => {
    stats()
      .then((s) => setPhotoCount(s.images ?? null))
      .catch(() => {})
    const saved = decodeState(location.hash.slice(1))
    if (saved) {
      setRows(saved.rows)
      setMeasure(saved.measure)
      void execute(saved.rows, saved.measure)
    }
  }, [execute])

  const loadMore = async () => {
    if (!run || moreBusy) return
    setMoreBusy(true)
    const mine = ticket.current
    try {
      const res = await search(run.payload, run.measure, run.results.length, PAGE)
      if (mine !== ticket.current) return
      setRun({ ...run, results: [...run.results, ...res.results], incomplete: res.incomplete, unexamined: res.unexamined })
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load more photos.')
    } finally {
      setMoreBusy(false)
    }
  }

  const changeMeasure = (m: Measure) => {
    setMeasure(m)
    if (run) void execute(rows, m)
  }

  const useExample = (ex: Example) => {
    setRows(ex.rows)
    void execute(ex.rows, measure)
  }

  const closeDetail = useCallback(() => {
    setOpen(null)
    const id = lastOpened.current
    requestAnimationFrame(() => {
      document.querySelector<HTMLElement>(`[data-photo="${id}"]`)?.focus()
    })
  }, [])

  const stepDetail = useCallback(
    (delta: number) => {
      setOpen((i) => {
        if (i === null || !run) return i
        const next = Math.min(Math.max(i + delta, 0), run.results.length - 1)
        lastOpened.current = run.results[next].image_id
        return next
      })
    },
    [run],
  )

  const detail = run && open !== null ? run.results[open] : null
  const changed = run !== null && encodeState(rows, run.measure) !== run.key
  const edgeTexts = run ? payloadEdges(run.payload).map((e) => e.text) : []
  const canMore =
    run !== null &&
    run.results.length < MAX_RESULTS &&
    run.results.length > 0 &&
    run.results.length % PAGE === 0 &&
    (run.metrics ? run.results.length < run.metrics.exact_count + run.metrics.near_count : true)

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="contours relative bg-navy text-white">
        <div className="grain absolute inset-0" aria-hidden />
        <div className="relative mx-auto flex max-w-[1400px] items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <img src="/favicon.svg" alt="" width={32} height={32} className="rounded-lg" />
            <h1 className="text-xl font-semibold leading-tight">Photo relationship search</h1>
          </div>
          {photoCount !== null && (
            <p className="tabular hidden text-sm text-shallow-edge sm:block">{photoCount.toLocaleString()} photos</p>
          )}
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-[1400px] flex-1 grid-cols-[minmax(0,1fr)] gap-6 px-4 py-5 sm:px-6 lg:grid-cols-[minmax(0,26rem)_minmax(0,1fr)] lg:items-start lg:gap-8 xl:grid-cols-[minmax(0,28rem)_minmax(0,1fr)]">
        <div className={`lg:sticky lg:top-4 ${phase === 'idle' ? 'order-2 lg:order-none' : ''}`}>
          {!showBuilder && run && (
            <div className="rounded-xl border border-shallow-edge bg-shallow/70 p-3 shadow-raised lg:hidden">
              <div className="mb-3 overflow-x-auto pb-1">
                <Chain rows={rows} />
              </div>
              <MeasureSelect value={measure} onChange={changeMeasure} compact />
              <button
                type="button"
                onClick={() => setShowBuilder(true)}
                className="mt-3 inline-flex min-h-11 items-center gap-1.5 rounded-md border border-shallow-edge bg-white px-3 text-sm font-semibold text-mark transition-colors hover:bg-mark-tint active:bg-mark-tint/70"
              >
                <Pencil size={15} aria-hidden />
                Edit query
              </button>
            </div>
          )}
          <div className={!showBuilder && run ? 'hidden lg:block' : ''}>
            <QueryBuilder
              rows={rows}
              onRows={setRows}
              measure={measure}
              onMeasure={changeMeasure}
              onSearch={() => void execute(rows, measure)}
              busy={phase === 'loading'}
            />
          </div>
        </div>

        <div ref={resultsTop} className={`min-w-0 scroll-mt-4 ${phase === 'idle' ? 'order-1 lg:order-none' : ''}`} aria-busy={phase === 'loading'}>
          <div className="sr-only" role="status" aria-live="polite">
            {phase === 'loading' && 'Searching'}
            {phase === 'done' && run && `${run.results.length} photos shown, ${run.metrics?.exact_count ?? 0} exact matches`}
          </div>

          {phase === 'idle' && <EmptyState onExample={useExample} />}

          {phase === 'error' && (
            <div role="alert" className="flex gap-3 rounded-lg border border-fault/40 bg-white px-4 py-3 text-sm">
              <AlertCircle size={18} className="mt-0.5 shrink-0 text-fault" aria-hidden />
              <div>
                <p className="font-semibold text-fault">The search did not run</p>
                <p className="mt-0.5 text-ink-soft">{error}</p>
                <button
                  type="button"
                  onClick={() => void execute(rows, measure)}
                  className="mt-2 min-h-10 rounded-md border border-shallow-edge px-3 text-sm font-semibold text-mark hover:bg-mark-tint active:bg-mark-tint/70"
                >
                  Try again
                </button>
              </div>
            </div>
          )}

          {phase === 'loading' && !run && <SkeletonGrid />}

          {run && phase !== 'idle' && phase !== 'error' && (
            <div className={phase === 'loading' ? 'opacity-50 transition-opacity' : ''}>
              {detail && open !== null ? (
                <DetailView
                  result={detail}
                  position={open}
                  total={run.results.length}
                  payload={run.payload}
                  measure={run.measure}
                  onBack={closeDetail}
                  onStep={stepDetail}
                />
              ) : null}

              {detail === null && run.warnings.length === 0 && run.results.length > 0 && (
                <div role="tablist" aria-label="Result views" className="mb-4 flex gap-6 border-b border-line">
                  {([['ranked', 'Ranked results'], ['compare', 'Compare measures']] as const).map(([id, label]) => (
                    <button
                      key={id}
                      type="button"
                      role="tab"
                      id={`tab-${id}`}
                      aria-selected={view === id}
                      aria-controls={`panel-${id}`}
                      onClick={() => {
                        setView(id)
                        if (id === 'compare') setCompareKey(JSON.stringify(run.payload))
                      }}
                      className={`-mb-px min-h-11 border-b-2 px-0.5 text-sm transition-colors ${
                        view === id ? 'border-ink font-semibold text-ink' : 'border-transparent font-medium text-ink-soft hover:text-ink'
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              )}

              {/* Stays mounted once opened, so switching tabs does not run the three searches again. */}
              {compareKey === JSON.stringify(run.payload) && run.warnings.length === 0 && (
                <div
                  role="tabpanel"
                  id="panel-compare"
                  aria-labelledby="tab-compare"
                  hidden={detail !== null || view !== 'compare'}
                >
                  <CompareView key={compareKey} payload={run.payload} />
                </div>
              )}

              <div hidden={detail !== null || view === 'compare'} id="panel-ranked" role="tabpanel" aria-labelledby="tab-ranked" className="space-y-4">
                <div>
                  <h2 className="text-xl font-semibold leading-snug">
                    {run.results.length === 0 ? 'No photos to show' : edgeTexts.join(', ')}
                  </h2>
                  {run.metrics && (
                    <p className="tabular mt-1 text-sm text-ink-soft">
                      Ranked by {MEASURE_INFO[run.measure].name.toLowerCase()}. {run.metrics.candidates.toLocaleString()} photos
                      considered in {(run.metrics.total_ms / 1000).toFixed(2)}&nbsp;s.
                    </p>
                  )}
                  {run.metrics && run.metrics.exact_count > 0 && run.results.some((r) => r.status !== 'exact') && (
                    <button
                      type="button"
                      onClick={() => document.getElementById('near-matches')?.scrollIntoView({ block: 'start' })}
                      className="mt-2 inline-flex min-h-10 items-center gap-1.5 rounded-md text-sm font-semibold text-mark hover:bg-mark-tint active:bg-mark-tint/70"
                    >
                      <ArrowDown size={15} aria-hidden />
                      Jump to near matches
                    </button>
                  )}
                  {changed && (
                    <p className="mt-2 text-sm font-medium text-buff-ink">
                      <span className="rounded bg-buff px-2 py-1">The query changed. Search again to update these results.</span>
                    </p>
                  )}
                </div>

                <IncompleteNotice reasons={run.incomplete as never} unexamined={run.unexamined} />

                {run.warnings.length > 0 && (
                  <div role="alert" className="flex gap-3 rounded-lg bg-buff px-4 py-3 text-sm text-buff-ink">
                    <TriangleAlert size={18} className="mt-0.5 shrink-0" aria-hidden />
                    <div>
                    <p className="font-semibold">No search was run</p>
                    <ul className="mt-1 list-disc pl-5">
                      {run.warnings.map((w) => (
                        <li key={w}>{w.charAt(0).toUpperCase() + w.slice(1)}</li>
                      ))}
                    </ul>
                    <UnknownWordFix
                      warnings={run.warnings}
                      onFix={(from, to) => {
                        const swap = (e: Row['src']) =>
                          e && e.label === from ? { var: e.var.replace(from, to), label: to } : e
                        const next = rows.map((r) => ({
                          ...r,
                          src: swap(r.src),
                          dst: swap(r.dst),
                          predicate: r.predicate.trim().toLowerCase() === from ? to : r.predicate,
                        }))
                        setRows(next)
                        void execute(next, measure)
                      }}
                    />
                    </div>
                  </div>
                )}

                {run.results.length === 0 && run.warnings.length === 0 && (
                  <p className="max-w-lg text-base leading-relaxed text-ink-soft">
                    No photo has any of these objects. Try fewer relationships, or a more common object.
                  </p>
                )}

                {phase === 'loading' && <SkeletonGrid />}

                {run.results.length > 0 && phase !== 'loading' && (
                  <ResultGrid
                    results={run.results}
                    metrics={run.metrics}
                    measure={run.measure}
                    edgeCount={run.payload.edges.length}
                    incomplete={run.incomplete.length > 0}
                    onOpen={(i) => {
                      lastOpened.current = run.results[i].image_id
                      setOpen(i)
                      window.scrollTo({ top: 0 })
                    }}
                  />
                )}

                {error && phase === 'done' && <p role="alert" className="text-sm text-fault">{error}</p>}

                {canMore && (
                  <div className="flex justify-center pt-2">
                    <button
                      type="button"
                      onClick={() => void loadMore()}
                      disabled={moreBusy}
                      className="min-h-11 rounded-lg border border-shallow-edge bg-white px-5 text-sm font-semibold text-mark shadow-raised transition-transform hover:bg-mark-tint active:scale-[0.985] disabled:opacity-60"
                    >
                      {moreBusy ? 'Loading' : 'Show more photos'}
                    </button>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </main>

      <footer className="border-t border-line bg-white/50">
        <p className="mx-auto max-w-[1400px] px-4 py-4 text-sm leading-relaxed text-ink-soft sm:px-6">
          Photos and labels come from{' '}
          <a
            className="font-medium text-mark underline decoration-mark/40 underline-offset-4 hover:decoration-mark"
            href="https://homes.cs.washington.edu/~ranjay/visualgenome/"
            target="_blank"
            rel="noreferrer"
          >
            Visual Genome
          </a>
          , used under{' '}
          <a
            className="font-medium text-mark underline decoration-mark/40 underline-offset-4 hover:decoration-mark"
            href="https://creativecommons.org/licenses/by/4.0/"
            target="_blank"
            rel="noreferrer"
          >
            CC BY 4.0
          </a>
          . Photos load from Stanford’s servers.
        </p>
      </footer>
    </div>
  )
}
