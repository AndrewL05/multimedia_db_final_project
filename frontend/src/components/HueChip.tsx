import type { Hue } from '../hue'

/** An object name drawn in its own colour, with its letter. */
export function HueChip({ hue, children, size = 'sm' }: { hue: Hue; children: React.ReactNode; size?: 'sm' | 'md' }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-medium text-ink ${
        size === 'md' ? 'py-1 pl-1 pr-3 text-base' : 'py-0.5 pl-0.5 pr-2.5 text-sm'
      }`}
      style={{ background: hue.tint, borderColor: hue.solid }}
    >
      <span
        aria-hidden
        className={`grid place-items-center rounded-full font-bold ${size === 'md' ? 'h-6 w-6 text-xs' : 'h-5 w-5 text-[0.65rem]'}`}
        style={{ background: hue.solid, color: hue.onSolid }}
      >
        {hue.letter}
      </span>
      {children}
    </span>
  )
}
