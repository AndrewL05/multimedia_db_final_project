/** One colour per query object, so a chip in the query and its box in a photo are visibly the same thing. */
export interface Hue {
  letter: string
  solid: string
  tint: string
  /** Text colour that stays readable on `solid`. */
  onSolid: string
}

export const HUES: Hue[] = [
  { letter: 'A', solid: 'oklch(0.55 0.11 200)', tint: 'oklch(0.93 0.035 200)', onSolid: 'white' },
  { letter: 'B', solid: 'oklch(0.7 0.14 65)', tint: 'oklch(0.94 0.05 80)', onSolid: 'oklch(0.2 0.03 60)' },
  { letter: 'C', solid: 'oklch(0.52 0.15 300)', tint: 'oklch(0.93 0.035 300)', onSolid: 'white' },
  { letter: 'D', solid: 'oklch(0.52 0.12 150)', tint: 'oklch(0.93 0.04 150)', onSolid: 'white' },
  { letter: 'E', solid: 'oklch(0.5 0.14 255)', tint: 'oklch(0.93 0.03 255)', onSolid: 'white' },
  { letter: 'F', solid: 'oklch(0.55 0.15 25)', tint: 'oklch(0.94 0.035 25)', onSolid: 'white' },
]

export const hueAt = (i: number): Hue => HUES[((i % HUES.length) + HUES.length) % HUES.length]

/** Hue for an object, by the order objects first appear in the query. */
export function hueOf(vertices: readonly { var: string }[], key: string): Hue {
  const i = vertices.findIndex((v) => v.var === key)
  return hueAt(i < 0 ? 0 : i)
}
