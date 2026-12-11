import { describe, expect, it } from 'vitest'
import { bearing, center } from './geometry'

describe('bearing', () => {
  it('runs between the facing edges of two boxes', () => {
    const b = bearing([0, 0, 100, 100], [300, 0, 100, 100], 10)!
    expect(b.from.x).toBeCloseTo(100)
    expect(b.to.x).toBeCloseTo(300)
    expect(b.from.y).toBeCloseTo(50)
    expect(b.mid.x).toBeCloseTo(200)
  })
  it('uses centres when boxes overlap', () => {
    const b = bearing([0, 0, 100, 100], [20, 0, 100, 100], 1)!
    expect(b.from).toEqual(center([0, 0, 100, 100]))
  })
  it('draws nothing when the boxes share a centre', () => {
    expect(bearing([0, 0, 100, 100], [0, 0, 100, 100], 5)).toBeNull()
  })
})
