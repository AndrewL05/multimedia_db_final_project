import { ArrowLeft, ChevronLeft, ChevronRight, Check, ExternalLink, Minus } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { bearing } from '../geometry'
import { MEASURE_INFO, scoreText } from '../measures'
import { displayName, payloadEdges } from '../query'
import type { Measure, QueryPayload, ResultRow } from '../types'
import { hueOf } from '../hue'
import { HueChip } from './HueChip'
import { PhotoFrame } from './PhotoFrame'
import { STATUS_MEANING, StatusBadge } from './StatusBadge'

interface Props {
  result: ResultRow
  position: number
  total: number
  payload: QueryPayload
  measure: Measure
  onBack: () => void
  onStep: (delta: number) => void
}

export function DetailView({ result, position, total, payload, measure, onBack, onStep }: Props) {
  const heading = useRef<HTMLHeadingElement>(null)
  const w = result.width ?? 0
  const h = result.height ?? 0
  const edges = payloadEdges(payload)
  const satisfied = new Set(result.satisfied)
  const found = new Map(result.matches.map((m) => [m.var, m]))
  const unit = Math.max(w, h) / 100
  const hue = (key: string) => hueOf(payload.vertices, key)
  const nameOf = (key: string) => {
    const v = payload.vertices.find((x) => x.var === key)
    return v ? displayName(v, payload.vertices) : key
  }

  useEffect(() => {
    heading.current?.focus()
  }, [result.image_id])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLElement && e.target.closest('input,textarea,select')) return
      if (e.key === 'ArrowLeft') onStep(-1)
      else if (e.key === 'ArrowRight') onStep(1)
      else if (e.key === 'Escape') onBack()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onBack, onStep])

  const lines = edges.flatMap((e, i) => {
    if (!satisfied.has(i)) return []
    const a = found.get(e.src)
    const b = found.get(e.dst)
    if (!a || !b || !w) return []
    const line = bearing(a.box, b.box, unit * 1.9)
    return line ? [{ i, e, line }] : []
  })
  const touched = new Set(lines.flatMap(({ e }) => [e.src, e.dst]))
  const missingObjects = payload.vertices.filter((v) => !found.has(v.var))

  return (
    <article aria-labelledby="detail-title" className="rise">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex min-h-11 items-center gap-1.5 rounded-md pr-3 text-sm font-semibold text-mark transition-colors hover:bg-mark-tint active:bg-mark-tint/70"
        >
          <ArrowLeft size={18} strokeWidth={2} aria-hidden className="ml-2" />
          Back to results
        </button>
        <div className="flex items-center gap-1">
          <span className="tabular mr-1 text-sm text-ink-soft">
            {position + 1} of {total.toLocaleString()}
          </span>
          <button
            type="button"
            onClick={() => onStep(-1)}
            disabled={position === 0}
            aria-label="Previous photo"
            className="grid h-11 w-11 place-items-center rounded-md border border-shallow-edge bg-white text-ink transition-colors hover:bg-shallow active:bg-shallow-edge disabled:opacity-40 disabled:hover:bg-white"
          >
            <ChevronLeft size={20} aria-hidden />
          </button>
          <button
            type="button"
            onClick={() => onStep(1)}
            disabled={position >= total - 1}
            aria-label="Next photo"
            className="grid h-11 w-11 place-items-center rounded-md border border-shallow-edge bg-white text-ink transition-colors hover:bg-shallow active:bg-shallow-edge disabled:opacity-40 disabled:hover:bg-white"
          >
            <ChevronRight size={20} aria-hidden />
          </button>
        </div>
      </div>

      <div className="mt-3 grid gap-5 xl:grid-cols-[minmax(0,1fr)_16rem]">
        <div>
          <div
            className="relative mx-auto w-full overflow-hidden rounded-xl bg-navy-deep shadow-floating"
            style={{ aspectRatio: w && h ? `${w} / ${h}` : '4 / 3', maxHeight: '75dvh' }}
          >
            <PhotoFrame
              url={result.url}
              available={result.available}
              alt={`Photo ${result.image_id}`}
              className="absolute inset-0 h-full w-full"
              fit="contain"
            />
            {w > 0 && h > 0 && (
              <>
                <svg
                  viewBox={`0 0 ${w} ${h}`}
                  className="pointer-events-none absolute inset-0 h-full w-full"
                  aria-hidden
                  preserveAspectRatio="none"
                >
                  {result.matches.map((m) => (
                    <rect
                      key={m.var}
                      x={m.box[0]}
                      y={m.box[1]}
                      width={m.box[2]}
                      height={m.box[3]}
                      fill="none"
                      stroke={hue(m.var).solid}
                      strokeWidth={3}
                      opacity={touched.size === 0 || touched.has(m.var) ? 1 : 0.45}
                      vectorEffect="non-scaling-stroke"
                    />
                  ))}
                  {lines.map(({ i, e, line }) => (
                    <g key={i}>
                      <line
                        x1={line.from.x}
                        y1={line.from.y}
                        x2={line.to.x}
                        y2={line.to.y}
                        stroke="white"
                        strokeWidth={5}
                        strokeLinecap="round"
                        vectorEffect="non-scaling-stroke"
                        opacity={0.85}
                      />
                      <line
                        x1={line.from.x}
                        y1={line.from.y}
                        x2={line.to.x}
                        y2={line.to.y}
                        stroke="#11242c"
                        strokeWidth={2.5}
                        strokeLinecap="round"
                        vectorEffect="non-scaling-stroke"
                      />
                      {line.nested && (
                        <circle
                          cx={line.to.x}
                          cy={line.to.y}
                          r={unit * 1.5}
                          fill="none"
                          stroke={hue(e.dst).solid}
                          strokeWidth={2}
                          strokeDasharray="4 3"
                          vectorEffect="non-scaling-stroke"
                        />
                      )}
                      <circle
                        cx={line.from.x}
                        cy={line.from.y}
                        r={unit * 0.75}
                        fill={hue(e.src).solid}
                        stroke="white"
                        strokeWidth={1.5}
                        vectorEffect="non-scaling-stroke"
                      />
                      <polygon
                        points={line.head.map((p) => `${p.x},${p.y}`).join(' ')}
                        fill="#11242c"
                        stroke="white"
                        strokeWidth={1.5}
                        strokeLinejoin="round"
                        vectorEffect="non-scaling-stroke"
                      />
                    </g>
                  ))}
                </svg>
                {result.matches.map((m) => (
                  <span
                    key={m.var}
                    className="pointer-events-none absolute max-w-[60%] truncate rounded-sm px-1.5 py-0.5 text-sm font-semibold leading-tight shadow-raised"
                    style={{
                      background: hue(m.var).solid,
                      color: hue(m.var).onSolid,
                      left: `${(m.box[0] / w) * 100}%`,
                      top: `${(m.box[1] / h) * 100}%`,
                      transform: m.box[1] / h < 0.08 ? 'none' : 'translateY(-100%)',
                    }}
                  >
                    {hue(m.var).letter} · {m.label}
                  </span>
                ))}
                {lines.map(({ i, e, line }) => (
                  <span
                    key={i}
                    className="chart-label pointer-events-none absolute max-w-[40%] -translate-x-1/2 -translate-y-1/2 truncate rounded-full bg-white px-2 py-0.5 text-sm leading-tight text-ink shadow-raised"
                    style={{ left: `${(line.mid.x / w) * 100}%`, top: `${(line.mid.y / h) * 100}%` }}
                  >
                    {e.predicate}
                  </span>
                ))}
              </>
            )}
          </div>
          <p className="mt-2 text-sm text-ink-soft">
            {result.matches.length > 0
              ? 'Boxes mark the objects found. Lines run from the first object to the second and are labelled with the relationship.'
              : 'No objects could be matched for this photo, so there is nothing to outline.'}
          </p>
        </div>

        <aside className="space-y-4" aria-label="Why this photo matched">
          <div>
            <h2 id="detail-title" ref={heading} tabIndex={-1} className="text-xl font-semibold outline-none">
              Photo {result.image_id}
            </h2>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <StatusBadge status={result.status} />
              <span className="tabular text-sm font-medium text-ink">{scoreText(measure, result, edges.length)}</span>
            </div>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">{STATUS_MEANING[result.status]}</p>
            <p className="mt-1 text-sm text-ink-soft">Ranked by {MEASURE_INFO[measure].name.toLowerCase()}.</p>
          </div>

          <div>
            <h3 className="text-base font-semibold">Your relationships</h3>
            <ul className="mt-2 space-y-1.5">
              {edges.map((e, i) => {
                const ok = satisfied.has(i)
                return (
                  <li key={i} className="flex items-start gap-2 text-sm">
                    {ok ? (
                      <Check size={16} strokeWidth={2.5} className="mt-0.5 shrink-0 text-mark" aria-hidden />
                    ) : (
                      <Minus size={16} strokeWidth={2.5} className="mt-0.5 shrink-0 text-ink-soft" aria-hidden />
                    )}
                    <span>
                      <span className="inline-flex flex-wrap items-center gap-x-1.5 gap-y-1">
                        <HueChip hue={hue(e.src)}>{nameOf(e.src)}</HueChip>
                        <i className="chart-label">{e.predicate}</i>
                        <HueChip hue={hue(e.dst)}>{nameOf(e.dst)}</HueChip>
                      </span>
                      <span className="mt-0.5 block text-ink-soft">
                        {ok ? 'Found' : result.status === 'unverified' ? 'Not checked' : 'Not labelled between these objects'}
                      </span>
                    </span>
                  </li>
                )
              })}
            </ul>
            {missingObjects.length > 0 && (
              <p className="mt-2 text-sm text-ink-soft">
                No match for {missingObjects.map((v) => displayName(v, payload.vertices)).join(', ')} in this photo’s labels.
              </p>
            )}
          </div>

          {result.url && (
            <a
              href={result.url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-10 items-center gap-1.5 text-sm font-medium text-mark underline decoration-mark/40 underline-offset-4 hover:decoration-mark"
            >
              Open the original photo
              <ExternalLink size={14} aria-hidden />
            </a>
          )}
        </aside>
      </div>
    </article>
  )
}
