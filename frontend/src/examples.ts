import type { Endpoint, Row } from './types'

const e = (label: string, letter = 'A'): Endpoint => ({ var: `${label} ${letter}`, label })

export interface Example {
  text: string
  rows: Row[]
}

const make = (text: string, triples: [Endpoint, string, Endpoint][]): Example => ({
  text,
  rows: triples.map(([src, predicate, dst], i) => ({ id: i + 1, src, predicate, dst })),
})

export const EXAMPLES: Example[] = [
  make('Person in a car, that car on a road', [
    [e('person'), 'in', e('car')],
    [e('car'), 'on', e('road')],
  ]),
  make('Person riding a horse', [[e('person'), 'riding', e('horse')]]),
  make('Person holding an umbrella', [[e('person'), 'holding', e('umbrella')]]),
  make('Person sitting on a bench, that bench next to a tree', [
    [e('person'), 'sitting on', e('bench')],
    [e('bench'), 'next to', e('tree')],
  ]),
  make('Dog on a bench', [[e('dog'), 'on', e('bench')]]),
  make('Person wearing a hat', [[e('person'), 'wearing', e('hat')]]),
]
