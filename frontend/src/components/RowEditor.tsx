import { useState } from 'react'
import { X } from 'lucide-react'
import { MAX_OBJECTS, displayName, nextVarName, variablesOf } from '../query'
import type { Endpoint, Row } from '../types'
import { useVocab } from '../useVocab'
import { Combobox, type Option } from './Combobox'

interface Props {
  row: Row
  index: number
  rows: Row[]
  onChange: (row: Row) => void
  onRemove: () => void
  canRemove: boolean
}

function ObjectField({
  row,
  side,
  rows,
  onChange,
  label,
}: {
  row: Row
  side: 'src' | 'dst'
  rows: Row[]
  onChange: (row: Row) => void
  label: string
}) {
  const current = row[side]
  const other = row[side === 'src' ? 'dst' : 'src']
  const [draft, setDraft] = useState<string | null>(null)
  const typed = draft?.trim().toLowerCase() ?? ''
  const { terms, loaded } = useVocab('label', typed, draft !== null)

  // The query as it would be with this end empty: what "same" and "another" refer to.
  const without = rows.map((r) => (r.id === row.id ? { ...r, [side]: null } : r))
  const others = variablesOf(without)
  const everyone = variablesOf(rows)
  const text = draft ?? (current ? displayName(current, everyone) : '')
  const full = others.length >= MAX_OBJECTS

  const options: Option[] = []
  for (const v of variablesOf(rows.filter((r) => r.id !== row.id))) {
    if (v.var === other?.var || (typed && !v.label.includes(typed))) continue
    options.push({ key: `use:${v.var}`, label: `Same ${displayName(v, others)}`, hint: 'already in query' })
  }
  const seen = new Set<string>()
  const addNew = (term: string) => {
    if (seen.has(term)) return
    seen.add(term)
    options.push({
      key: `new:${term}`,
      label: others.some((v) => v.label === term) ? `Another ${term}` : term,
      hint: full ? `${MAX_OBJECTS} objects at most` : undefined,
      disabled: full,
    })
  }
  terms.forEach(addNew)
  if (typed && loaded && terms.length === 0) addNew(typed)

  const commit = (o: Option) => {
    const end: Endpoint = o.key.startsWith('use:')
      ? others.find((v) => v.var === o.key.slice(4))!
      : { var: nextVarName(o.key.slice(4), others), label: o.key.slice(4) }
    onChange({ ...row, [side]: end })
    setDraft(null)
  }

  return (
    <Combobox
      text={text}
      onText={setDraft}
      options={options}
      onPick={commit}
      onBlurText={() => {
        const exact = typed ? options.find((o) => !o.disabled && (o.key === `new:${typed}` || o.label.toLowerCase() === typed)) : undefined
        if (exact) commit(exact)
        else setDraft(null)
      }}
      label={label}
      placeholder="object"
    />
  )
}

export function RowEditor({ row, index, rows, onChange, onRemove, canRemove }: Props) {
  const [focused, setFocused] = useState(false)
  const { terms: predicates } = useVocab('predicate', row.predicate, focused)
  const options: Option[] = predicates.map((p) => ({ key: p, label: p }))
  const n = index + 1

  return (
    <li className="rise grid grid-cols-[minmax(0,1fr)_2.5rem] items-center gap-1.5">
      <div
        className="grid grid-cols-[minmax(0,1fr)_minmax(0,0.9fr)_minmax(0,1fr)] gap-1.5"
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        role="group"
        aria-label={`Relationship ${n}`}
      >
        <ObjectField row={row} side="src" rows={rows} onChange={onChange} label={`Relationship ${n}: first object`} />
        <Combobox
          text={row.predicate}
          onText={(predicate) => onChange({ ...row, predicate })}
          options={options}
          onPick={(o) => onChange({ ...row, predicate: o.label })}
          label={`Relationship ${n}: how they relate`}
          placeholder="relation"
        />
        <ObjectField row={row} side="dst" rows={rows} onChange={onChange} label={`Relationship ${n}: second object`} />
      </div>
      <button
        type="button"
        onClick={onRemove}
        disabled={!canRemove}
        aria-label={`Remove relationship ${n}`}
        className="grid h-10 w-10 place-items-center rounded-md text-ink-soft transition-colors hover:bg-shallow hover:text-fault active:bg-shallow-edge disabled:opacity-30 disabled:hover:bg-transparent disabled:hover:text-ink-soft"
      >
        <X size={18} strokeWidth={1.75} aria-hidden />
      </button>
    </li>
  )
}
