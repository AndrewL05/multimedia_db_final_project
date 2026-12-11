import { Plus, Search } from 'lucide-react'
import { MAX_ROWS, connectionProblem, isComplete } from '../query'
import type { Measure, Row } from '../types'
import { MeasureSelect } from './MeasureSelect'
import { RowEditor } from './RowEditor'

interface Props {
  rows: Row[]
  onRows: (rows: Row[]) => void
  measure: Measure
  onMeasure: (m: Measure) => void
  onSearch: () => void
  busy: boolean
}

let nextId = 1000

export function QueryBuilder({ rows, onRows, measure, onMeasure, onSearch, busy }: Props) {
  const complete = rows.filter(isComplete).length
  const problem = connectionProblem(rows)
  const canSearch = complete > 0 && !problem && !busy
  const incomplete = rows.length - complete

  const setRow = (next: Row) => onRows(rows.map((r) => (r.id === next.id ? next : r)))

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (canSearch) onSearch()
      }}
      className="rounded-xl border border-shallow-edge bg-shallow/70 p-4 shadow-raised sm:p-5"
      aria-label="Query builder"
    >
      <h2 className="text-xl font-semibold leading-snug text-ink">Find photos where</h2>
      <p className="mt-1 text-sm text-ink-soft">
        Pick two objects and how they relate. Choose “Same” to point at an object from another row.
      </p>

      <ul className="mt-4 space-y-2.5">
        {rows.map((row, i) => (
          <RowEditor
            key={row.id}
            row={row}
            index={i}
            rows={rows}
            onChange={setRow}
            onRemove={() => onRows(rows.filter((r) => r.id !== row.id))}
            canRemove={rows.length > 1}
          />
        ))}
      </ul>

      <button
        type="button"
        onClick={() => onRows([...rows, { id: nextId++, src: null, predicate: '', dst: null }])}
        disabled={rows.length >= MAX_ROWS}
        className="mt-3 inline-flex min-h-10 items-center gap-1.5 rounded-md px-2 text-sm font-medium text-mark transition-colors hover:bg-mark-tint active:bg-mark-tint/70 disabled:text-ink-soft/60 disabled:hover:bg-transparent"
      >
        <Plus size={16} strokeWidth={2} aria-hidden />
        {rows.length >= MAX_ROWS ? `${MAX_ROWS} relationships at most` : 'Add a relationship'}
      </button>

      {problem && (
        <p role="alert" className="mt-3 rounded-md bg-buff px-3 py-2 text-sm text-buff-ink">
          {problem}
        </p>
      )}

      <div className="mt-5 border-t border-shallow-edge pt-4">
        <MeasureSelect value={measure} onChange={onMeasure} />
      </div>

      <button
        type="submit"
        disabled={!canSearch}
        className="mt-5 flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-mark px-4 text-base font-semibold text-white shadow-raised transition-[transform,background-color] hover:bg-mark-deep active:scale-[0.985] disabled:bg-shallow-edge disabled:text-ink-soft disabled:shadow-none"
      >
        <Search size={18} strokeWidth={2.25} aria-hidden />
        {busy ? 'Searching' : 'Search photos'}
      </button>
      {complete === 0 && (
        <p className="mt-2 text-center text-sm text-ink-soft">Fill in both objects and the relation to search.</p>
      )}
      {complete > 0 && incomplete > 0 && !problem && (
        <p className="mt-2 text-center text-sm text-ink-soft">
          {incomplete === 1 ? '1 unfinished row is left out.' : `${incomplete} unfinished rows are left out.`}
        </p>
      )}
    </form>
  )
}
