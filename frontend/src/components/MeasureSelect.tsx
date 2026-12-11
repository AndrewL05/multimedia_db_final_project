import { useId, useRef } from 'react'
import { MEASURE_INFO, MEASURE_ORDER } from '../measures'
import type { Measure } from '../types'

interface Props {
  value: Measure
  onChange: (m: Measure) => void
  compact?: boolean
}

export function MeasureSelect({ value, onChange, compact = false }: Props) {
  const id = useId()
  const refs = useRef<Record<string, HTMLButtonElement | null>>({})

  const onKey = (e: React.KeyboardEvent, i: number) => {
    const step = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0
    if (!step) return
    e.preventDefault()
    const next = MEASURE_ORDER[(i + step + MEASURE_ORDER.length) % MEASURE_ORDER.length]
    onChange(next)
    refs.current[next]?.focus()
  }

  return (
    <div>
      <div id={`${id}-label`} className="mb-1.5 text-sm font-medium text-ink">
        Rank photos by
      </div>
      <div
        role="radiogroup"
        aria-labelledby={`${id}-label`}
        className="grid grid-cols-3 gap-0.5 rounded-lg border border-shallow-edge bg-shallow p-0.5"
      >
        {MEASURE_ORDER.map((m, i) => {
          const selected = m === value
          return (
            <button
              key={m}
              ref={(el) => {
                refs.current[m] = el
              }}
              type="button"
              role="radio"
              aria-checked={selected}
              tabIndex={selected ? 0 : -1}
              onClick={() => onChange(m)}
              onKeyDown={(e) => onKey(e, i)}
              className={`min-h-11 rounded-md px-1 py-1 text-center text-sm font-medium leading-tight transition-colors ${
                selected
                  ? 'bg-white text-ink shadow-raised'
                  : 'text-ink-soft hover:bg-white/60 hover:text-ink active:bg-white/80'
              }`}
            >
              {MEASURE_INFO[m].name}
            </button>
          )
        })}
      </div>
      {!compact && (
        <p className="mt-2 text-sm leading-relaxed text-ink-soft" aria-live="polite">
          {MEASURE_INFO[value].explain}
        </p>
      )}
    </div>
  )
}
