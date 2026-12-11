import type { Measure } from './types'

export const MEASURE_INFO: Record<Measure, { name: string; short: string; explain: string }> = {
  edit: {
    name: 'Edit cost',
    short: 'Fewest changes',
    explain:
      'Counts the changes needed to make the photo match your query. A missing object costs 1 and so does a missing or reversed relationship. Lower is better.',
  },
  overlap: {
    name: 'Relation overlap',
    short: 'Relationships anywhere',
    explain:
      'Counts how many of your relationships appear anywhere in the photo, even between different objects. Higher is better.',
  },
  objects: {
    name: 'Object counts',
    short: 'Objects only',
    explain: 'Compares the objects you named with every object in the photo and ignores how they relate. Higher is better.',
  },
}

export const MEASURE_ORDER: Measure[] = ['edit', 'overlap', 'objects']

import type { ResultRow } from './types'

/** One line that says what the score means for the measure in use. */
export function scoreText(measure: Measure, r: ResultRow, edgeCount: number): string {
  if (measure === 'edit') {
    const cost = Math.round(r.score)
    if (r.status === 'exact') return 'Cost 0'
    return r.bound ? `Cost at least ${cost}` : `Cost ${cost}`
  }
  if (measure === 'overlap') {
    const found = Math.round(r.score * edgeCount)
    return `${found} of ${edgeCount} ${edgeCount === 1 ? 'relationship' : 'relationships'} found`
  }
  return `Object match ${Math.round(r.score * 100)}%`
}
