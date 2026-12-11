import type { Endpoint, Measure, QueryPayload, Row } from './types'

export const MAX_ROWS = 8
export const MAX_OBJECTS = 6
export const MEASURES: Measure[] = ['objects', 'overlap', 'edit']

const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

/** "car A", then "car B", filling any gap first. */
export function nextVarName(label: string, variables: readonly Endpoint[]): string {
  const taken = new Set(variables.filter((v) => v.label === label).map((v) => v.var))
  for (const letter of LETTERS) {
    const name = `${label} ${letter}`
    if (!taken.has(name)) return name
  }
  return `${label} ${taken.size + 1}`
}

/** Every distinct object used by any row, in order of first appearance. */
export function variablesOf(rows: readonly Row[]): Endpoint[] {
  const seen = new Map<string, Endpoint>()
  for (const row of rows) {
    for (const end of [row.src, row.dst]) {
      if (end && !seen.has(end.var)) seen.set(end.var, end)
    }
  }
  return [...seen.values()]
}

export function isComplete(row: Row): row is Row & { src: Endpoint; dst: Endpoint } {
  return row.src !== null && row.dst !== null && row.predicate.trim() !== ''
}

/** The query the API receives: complete rows only, and only the objects they use. */
export function buildPayload(rows: readonly Row[]): QueryPayload {
  const complete = rows.filter(isComplete)
  return {
    vertices: variablesOf(complete).map((v) => ({ var: v.var, label: v.label })),
    edges: complete.map((r) => ({ src: r.src.var, predicate: r.predicate.trim(), dst: r.dst.var })),
  }
}

/** Plain name for an object: "car" when there is one car, "car A" when there are several. */
export function displayName(end: Endpoint, all: readonly { var: string; label: string }[]): string {
  return all.filter((v) => v.label === end.label).length > 1 ? end.var : end.label
}

export interface EdgeText {
  src: string
  predicate: string
  dst: string
  text: string
}

/** Sentence for each edge, in the order sent, so result indexes line up with the list. */
export function payloadEdges(payload: QueryPayload): EdgeText[] {
  const byVar = new Map(payload.vertices.map((v) => [v.var, v]))
  const name = (key: string) => {
    const v = byVar.get(key) ?? { var: key, label: key }
    return displayName(v, payload.vertices)
  }
  return payload.edges.map((e) => ({
    src: e.src,
    predicate: e.predicate,
    dst: e.dst,
    text: `${name(e.src)} ${e.predicate} ${name(e.dst)}`,
  }))
}

/** A plain-words reason the complete rows cannot form one query, or null. */
export function connectionProblem(rows: readonly Row[]): string | null {
  const complete = rows.filter(isComplete)
  if (complete.length < 2) return null
  const parent = new Map<string, string>()
  const find = (x: string): string => {
    let root = x
    while (parent.get(root) !== root) root = parent.get(root) ?? root
    return root
  }
  for (const r of complete) {
    for (const v of [r.src.var, r.dst.var]) if (!parent.has(v)) parent.set(v, v)
    parent.set(find(r.src.var), find(r.dst.var))
  }
  const roots = new Set([...parent.keys()].map(find))
  return roots.size > 1 ? 'Rows must share an object. Pick "same" for an object that appears in another row.' : null
}

interface Saved {
  m: Measure
  r: { s: [string, string] | null; p: string; d: [string, string] | null }[]
}

const pair = (e: Endpoint | null): [string, string] | null => (e ? [e.var, e.label] : null)
const endpoint = (x: unknown): Endpoint | null =>
  Array.isArray(x) && typeof x[0] === 'string' && typeof x[1] === 'string' ? { var: x[0], label: x[1] } : null

export function encodeState(rows: readonly Row[], measure: Measure): string {
  const saved: Saved = { m: measure, r: rows.map((r) => ({ s: pair(r.src), p: r.predicate, d: pair(r.dst) })) }
  return btoa(encodeURIComponent(JSON.stringify(saved)))
}

export function decodeState(text: string): { rows: Row[]; measure: Measure } | null {
  try {
    const saved = JSON.parse(decodeURIComponent(atob(text))) as Partial<Saved>
    if (!saved || !MEASURES.includes(saved.m as Measure) || !Array.isArray(saved.r)) return null
    const rows = saved.r.slice(0, MAX_ROWS).map((r, i) => ({
      id: i + 1,
      src: endpoint(r.s),
      predicate: typeof r.p === 'string' ? r.p.slice(0, 50) : '',
      dst: endpoint(r.d),
    }))
    return rows.length ? { rows, measure: saved.m as Measure } : null
  } catch {
    return null
  }
}
