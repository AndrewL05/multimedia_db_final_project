export type Box = [number, number, number, number]
export interface Pt {
  x: number
  y: number
}

export const center = (b: Box): Pt => ({ x: b[0] + b[2] / 2, y: b[1] + b[3] / 2 })

/** Where a line from this box's centre toward another point leaves the box. */
function leave(b: Box, toward: Pt): { point: Pt; t: number } {
  const c = center(b)
  const dx = toward.x - c.x
  const dy = toward.y - c.y
  const tx = dx > 0 ? (b[0] + b[2] - c.x) / dx : dx < 0 ? (b[0] - c.x) / dx : Infinity
  const ty = dy > 0 ? (b[1] + b[3] - c.y) / dy : dy < 0 ? (b[1] - c.y) / dy : Infinity
  const t = Math.min(tx, ty, 1)
  return { point: { x: c.x + dx * t, y: c.y + dy * t }, t }
}

export interface Bearing {
  from: Pt
  to: Pt
  mid: Pt
  head: [Pt, Pt, Pt]
  /** True when the boxes overlap, so the line runs centre to centre. */
  nested: boolean
}

/** A line from one box to another, trimmed to their edges, with an arrowhead of the given size. */
export function bearing(a: Box, b: Box, size: number): Bearing | null {
  const ca = center(a)
  const cb = center(b)
  const out = leave(a, cb)
  const inn = leave(b, ca)
  let from = out.point
  let to = inn.point
  const nested = out.t + inn.t >= 1
  // Boxes that overlap leave no gap to draw in: use the centres.
  if (nested) {
    from = ca
    to = cb
  }
  const dx = to.x - from.x
  const dy = to.y - from.y
  const len = Math.hypot(dx, dy)
  if (len < size * 1.5) return null
  const ux = dx / len
  const uy = dy / len
  const base = { x: to.x - ux * size, y: to.y - uy * size }
  return {
    from,
    to,
    nested,
    mid: { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 },
    head: [to, { x: base.x - uy * size * 0.45, y: base.y + ux * size * 0.45 }, { x: base.x + uy * size * 0.45, y: base.y - ux * size * 0.45 }],
  }
}
