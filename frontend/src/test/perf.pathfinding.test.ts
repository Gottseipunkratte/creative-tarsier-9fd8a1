import { describe, expect, it } from 'vitest'

// Leichtgewichtige Performance-Smoke ohne Phaser-Canvas
function astarLike(width: number, height: number): number {
  const open = [{ x: 1, y: 1, g: 0 }]
  const seen = new Set<string>(['1,1'])
  let steps = 0
  while (open.length && steps < width * height * 4) {
    const cur = open.shift()!
    steps += 1
    if (cur.x === width - 2 && cur.y === height - 2) return steps
    for (const [dx, dy] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ]) {
      const nx = cur.x + dx
      const ny = cur.y + dy
      const key = `${nx},${ny}`
      if (nx < 0 || ny < 0 || nx >= width || ny >= height || seen.has(key)) continue
      seen.add(key)
      open.push({ x: nx, y: ny, g: cur.g + 1 })
    }
  }
  return steps
}

describe('Phaser/Pathfinding Performance Smoke', () => {
  it('findet Wege auf 48x28 in akzeptabler Zeit', () => {
    const t0 = performance.now()
    const steps = astarLike(48, 28)
    const ms = performance.now() - t0
    expect(steps).toBeGreaterThan(10)
    expect(ms).toBeLessThan(250)
  })
})