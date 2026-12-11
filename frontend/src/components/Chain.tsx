import type { Row } from '../types'

/** A query drawn as marks joined by labelled lines, read left to right. */
export function Chain({ rows }: { rows: Row[] }) {
  const nodes: string[] = []
  rows.forEach((r, i) => {
    if (i === 0 && r.src) nodes.push(r.src.label)
    if (r.dst) nodes.push(r.dst.label)
  })
  return (
    <span aria-hidden className="flex w-full items-center">
      {nodes.map((label, i) => (
        <span key={i} className="flex min-w-0 items-center">
          {i > 0 && (
            <span className="relative mx-1 flex min-w-[3.25rem] flex-1 flex-col items-center">
              <span className="chart-label max-w-[6.5rem] truncate px-1 text-sm leading-tight text-mark-deep">
                {rows[i - 1].predicate}
              </span>
              <span className="relative h-px w-full bg-mark">
                <svg className="absolute -right-px top-1/2 block -translate-y-1/2" width="9" height="9" viewBox="0 0 9 9">
                  <path d="M0 0 L9 4.5 L0 9 Z" fill="#a3206f" />
                </svg>
              </span>
            </span>
          )}
          <span className="flex shrink-0 items-center gap-1.5 text-base font-medium text-ink">
            <svg width="10" height="10" viewBox="0 0 10 10">
              <circle cx="5" cy="5" r="3.6" fill="white" stroke="#0f3a4a" strokeWidth="1.6" />
            </svg>
            {label}
          </span>
        </span>
      ))}
    </span>
  )
}
