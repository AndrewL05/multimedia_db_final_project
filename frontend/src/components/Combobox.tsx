import { useId, useRef, useState } from 'react'

export interface Option {
  key: string
  label: string
  hint?: string
  disabled?: boolean
}

interface Props {
  text: string
  onText: (text: string) => void
  options: Option[]
  onPick: (option: Option) => void
  /** Called on Enter or blur when no option is highlighted. */
  onBlurText?: () => void
  label: string
  placeholder: string
  invalid?: boolean
}

/** Text input with a list of suggestions. Follows the ARIA 1.2 combobox pattern. */
export function Combobox({ text, onText, options, onPick, onBlurText, label, placeholder, invalid }: Props) {
  const id = useId()
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const inputRef = useRef<HTMLInputElement>(null)
  const listId = `${id}-list`
  const shown = open && options.length > 0
  const activeIndex = Math.min(active, Math.max(options.length - 1, 0))

  const pick = (o: Option) => {
    if (o.disabled) return
    onPick(o)
    setOpen(false)
  }

  const move = (delta: number) => {
    if (!options.length) return
    let i = activeIndex
    for (let n = 0; n < options.length; n++) {
      i = (i + delta + options.length) % options.length
      if (!options[i].disabled) break
    }
    setActive(i)
  }

  return (
    <div className="relative min-w-0">
      <input
        ref={inputRef}
        role="combobox"
        aria-expanded={shown}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={shown ? `${id}-${activeIndex}` : undefined}
        aria-label={label}
        aria-invalid={invalid || undefined}
        autoComplete="off"
        autoCapitalize="off"
        spellCheck={false}
        placeholder={placeholder}
        value={text}
        className={`h-11 w-full min-w-0 rounded-md border bg-white px-2.5 text-base text-ink placeholder:text-ink-soft hover:border-navy/50 sm:text-sm ${
          invalid ? 'border-fault' : 'border-shallow-edge'
        }`}
        onFocus={(e) => {
          e.currentTarget.select()
          setOpen(true)
        }}
        onChange={(e) => {
          onText(e.target.value)
          setOpen(true)
          setActive(0)
        }}
        onBlur={() => {
          setOpen(false)
          onBlurText?.()
        }}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown') {
            e.preventDefault()
            if (!open) setOpen(true)
            else move(1)
          } else if (e.key === 'ArrowUp') {
            e.preventDefault()
            move(-1)
          } else if (e.key === 'Enter') {
            if (shown && options[activeIndex] && !options[activeIndex].disabled) {
              e.preventDefault()
              pick(options[activeIndex])
            } else {
              onBlurText?.()
              setOpen(false)
            }
          } else if (e.key === 'Escape' && open) {
            e.stopPropagation()
            setOpen(false)
            onBlurText?.()
          }
        }}
      />
      {shown && (
        <ul
          id={listId}
          role="listbox"
          aria-label={`${label} suggestions`}
          className="absolute left-0 top-full z-30 mt-1 max-h-64 w-max min-w-full max-w-[16rem] overflow-auto rounded-md border border-shallow-edge bg-white py-1 shadow-floating"
        >
          {options.map((o, i) => (
            <li
              key={o.key}
              id={`${id}-${i}`}
              role="option"
              aria-selected={i === activeIndex}
              aria-disabled={o.disabled || undefined}
              onMouseDown={(e) => {
                e.preventDefault()
                pick(o)
              }}
              onMouseEnter={() => !o.disabled && setActive(i)}
              className={`flex min-h-10 items-baseline justify-between gap-3 px-3 py-2 text-sm ${
                o.disabled ? 'text-ink-soft/60' : 'cursor-pointer'
              } ${i === activeIndex && !o.disabled ? 'bg-mark-tint text-ink' : ''}`}
            >
              <span className="truncate">{o.label}</span>
              {o.hint && <span className="shrink-0 text-xs text-ink-soft">{o.hint}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
