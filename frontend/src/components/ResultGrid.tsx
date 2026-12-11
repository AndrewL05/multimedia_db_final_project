import { Fragment } from 'react'
import { MEASURE_INFO, scoreText } from '../measures'
import type { Measure, Metrics, ResultRow } from '../types'
import { ResultCard } from './ResultCard'

interface Props {
  results: ResultRow[]
  metrics: Metrics | null
  measure: Measure
  edgeCount: number
  incomplete: boolean
  onOpen: (index: number) => void
}

const atLeast = (n: number, incomplete: boolean) => `${incomplete ? 'at least ' : ''}${n.toLocaleString()}`

export function ResultGrid({ results, metrics, measure, edgeCount, incomplete, onOpen }: Props) {
  return (
    <ol className="grid grid-cols-[repeat(auto-fill,minmax(9.5rem,1fr))] gap-x-3 gap-y-5 sm:gap-x-4">
      {results.map((r, i) => {
        const startsGroup = i === 0 || (results[i - 1].status === 'exact') !== (r.status === 'exact')
        const exact = r.status === 'exact'
        return (
          <Fragment key={r.image_id}>
            {startsGroup && (
              <li className="col-span-full flex flex-wrap items-baseline gap-x-3 border-b border-line pb-2 pt-1 first:pt-0">
                <h3 id={exact ? undefined : 'near-matches'} className="scroll-mt-4 text-lg font-semibold">
                  {exact && metrics
                    ? `${atLeast(metrics.exact_count, incomplete)} exact ${metrics.exact_count === 1 ? 'match' : 'matches'}`
                    : exact
                      ? 'Exact matches'
                      : 'Near matches'}
                </h3>
                <p className="text-sm text-ink-soft">
                  {exact
                    ? 'Every relationship is in the photo, between the same objects.'
                    : `Ranked by ${MEASURE_INFO[measure].name.toLowerCase()}. Some of the query is missing.`}
                </p>
              </li>
            )}
            <ResultCard result={r} scoreLine={scoreText(measure, r, edgeCount)} onOpen={() => onOpen(i)} />
          </Fragment>
        )
      })}
    </ol>
  )
}

export function SkeletonGrid() {
  return (
    <div aria-hidden className="grid grid-cols-[repeat(auto-fill,minmax(9.5rem,1fr))] gap-x-3 gap-y-5 sm:gap-x-4">
      {Array.from({ length: 8 }, (_, i) => (
        <div key={i}>
          <div className="sweep relative aspect-[4/3] overflow-hidden rounded-lg bg-shallow" />
          <div className="mt-2 h-3.5 w-2/3 rounded bg-shallow" />
        </div>
      ))}
    </div>
  )
}
