import { describe, expect, it } from 'vitest'
import { astar } from './pathfinding'
import { activityForStatus, STATUS_TO_ACTIVITY } from './statusMapping'

describe('astar', () => {
  it('findet einen Weg um Hindernisse', () => {
    const grid = [
      [true, true, true, true],
      [true, false, false, true],
      [true, true, true, true],
    ]
    const path = astar(grid, { x: 0, y: 0 }, { x: 3, y: 0 })
    expect(path.length).toBeGreaterThan(0)
    expect(path[0]).toEqual({ x: 0, y: 0 })
    expect(path[path.length - 1]).toEqual({ x: 3, y: 0 })
  })

  it('liefert leeren Pfad wenn Ziel blockiert', () => {
    const grid = [
      [true, true],
      [true, false],
    ]
    expect(astar(grid, { x: 0, y: 0 }, { x: 1, y: 1 })).toEqual([])
  })
})

describe('status mapping', () => {
  it('mappt Backend-Status auf visuelle Aktivitaeten', () => {
    expect(STATUS_TO_ACTIVITY.working).toBe('working')
    expect(STATUS_TO_ACTIVITY.meeting).toBe('meeting')
    expect(activityForStatus('idle')).toBe('waiting')
    expect(activityForStatus('working', 'files.write')).toBe('writing')
    expect(activityForStatus('working', 'docs.pdf')).toBe('documents')
  })
})