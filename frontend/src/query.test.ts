import { describe, expect, it } from 'vitest'
import {
  buildPayload,
  connectionProblem,
  decodeState,
  encodeState,
  nextVarName,
  payloadEdges,
  variablesOf,
} from './query'
import type { Row } from './types'

const car = { var: 'car A', label: 'car' }
const person = { var: 'person A', label: 'person' }
const road = { var: 'road A', label: 'road' }

const row = (id: number, src: Row['src'], predicate: string, dst: Row['dst']): Row => ({ id, src, predicate, dst })

describe('nextVarName', () => {
  it('starts at A', () => expect(nextVarName('car', [])).toBe('car A'))
  it('moves to B when A is taken', () => expect(nextVarName('car', [car])).toBe('car B'))
  it('ignores other labels', () => expect(nextVarName('car', [person])).toBe('car A'))
  it('fills a gap', () => expect(nextVarName('car', [{ var: 'car B', label: 'car' }])).toBe('car A'))
})

describe('variablesOf', () => {
  it('lists a variable reused across rows once', () => {
    const rows = [row(1, person, 'in', car), row(2, car, 'on', road)]
    expect(variablesOf(rows).map((v) => v.var)).toEqual(['person A', 'car A', 'road A'])
  })
  it('skips empty ends', () => expect(variablesOf([row(1, person, '', null)])).toEqual([person]))
})

describe('buildPayload', () => {
  it('keeps only complete rows and the variables they use', () => {
    const rows = [row(1, person, 'in', car), row(2, car, 'on', null), row(3, road, ' ', car)]
    expect(buildPayload(rows)).toEqual({
      vertices: [
        { var: 'person A', label: 'person' },
        { var: 'car A', label: 'car' },
      ],
      edges: [{ src: 'person A', predicate: 'in', dst: 'car A' }],
    })
  })
  it('sends a reused variable once', () => {
    const p = buildPayload([row(1, person, 'in', car), row(2, car, 'on', road)])
    expect(p.vertices).toHaveLength(3)
    expect(p.edges).toHaveLength(2)
  })
  it('trims the predicate', () => {
    expect(buildPayload([row(1, person, '  in ', car)]).edges[0].predicate).toBe('in')
  })
})

describe('payloadEdges', () => {
  it('names the edges in the order they were sent', () => {
    const rows = [row(1, person, 'in', car), row(2, car, 'on', road)]
    expect(payloadEdges(buildPayload(rows)).map((e) => e.text)).toEqual(['person in car', 'car on road'])
  })
  it('shows A and B only when the label is used twice', () => {
    const car2 = { var: 'car B', label: 'car' }
    const p = buildPayload([row(1, person, 'in', car), row(2, { var: 'person B', label: 'person' }, 'in', car2)])
    expect(payloadEdges(p).map((e) => e.text)).toEqual(['person A in car A', 'person B in car B'])
  })
})

describe('connectionProblem', () => {
  it('is null for a single row', () => expect(connectionProblem([row(1, person, 'in', car)])).toBeNull())
  it('is null when rows share an object', () => {
    expect(connectionProblem([row(1, person, 'in', car), row(2, car, 'on', road)])).toBeNull()
  })
  it('names the problem when rows are separate', () => {
    const other = { var: 'dog A', label: 'dog' }
    const bench = { var: 'bench A', label: 'bench' }
    expect(connectionProblem([row(1, person, 'in', car), row(2, other, 'on', bench)])).toMatch(/share/i)
  })
  it('ignores incomplete rows', () => {
    expect(connectionProblem([row(1, person, 'in', car), row(2, road, '', null)])).toBeNull()
  })
})

describe('state in the address', () => {
  it('round-trips rows and measure', () => {
    const rows = [row(1, person, 'in', car), row(2, car, 'on', road)]
    const back = decodeState(encodeState(rows, 'overlap'))
    expect(back?.measure).toBe('overlap')
    expect(buildPayload(back!.rows)).toEqual(buildPayload(rows))
  })
  it('rejects junk', () => {
    expect(decodeState('')).toBeNull()
    expect(decodeState('%%%')).toBeNull()
    expect(decodeState(btoa('{"x":1}'))).toBeNull()
  })
})
