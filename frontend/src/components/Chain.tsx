import { hueAt } from '../hue'
import { variablesOf } from '../query'
import type { Endpoint, Row } from '../types'

/** A query drawn as coloured marks joined by labelled lines, read left to right. */
export function Chain({ rows }: { rows: Row[] }) {
  const all = variablesOf(rows)
  const nodes: Endpoint[] = []
  rows.forEach((r, i) => {
    if (i === 0 && r.src) nodes.push(r.src)
    if (r.dst) nodes.push(r.dst)
  })
  return (
    <span aria-hidden className="flex w-full flex-wrap items-center gap-y-2">
      {nodes.map((node, i) => {
        const hue = hueAt(Math.max(0, all.findIndex((v) => v.var === node.var)))
        return (
          <span key={i} className="flex items-center">
            {i > 0 && (
              <span className="relative mx-1 flex min-w-[3.5rem] flex-none flex-col items-stretch">
                <span className="chart-label whitespace-nowrap px-1 text-center text-sm leading-tight text-ink">
                  {rows[i - 1].predicate}
                </span>
                <span className="relative h-px w-full bg-ink">
                  <svg className="absolute -right-px top-1/2 block -translate-y-1/2" width="9" height="9" viewBox="0 0 9 9">
                    <path d="M0 0 L9 4.5 L0 9 Z" fill="#11242c" />
                  </svg>
                </span>
              </span>
            )}
            <span
              className="flex shrink-0 items-center gap-1.5 rounded-full border py-0.5 pl-0.5 pr-2.5 text-base font-medium text-ink"
              style={{ background: hue.tint, borderColor: hue.solid }}
            >
              <span
                className="grid h-5 w-5 place-items-center rounded-full text-[0.65rem] font-bold"
                style={{ background: hue.solid, color: hue.onSolid }}
              >
                {hue.letter}
              </span>
              {node.label}
            </span>
          </span>
        )
      })}
    </span>
  )
}
