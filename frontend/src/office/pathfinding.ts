/** A*-Wegfindung auf einem Boolean-Grid (true = begehbar). */

export type Point = { x: number; y: number }

export function heuristic(a: Point, b: Point): number {
  return Math.abs(a.x - b.x) + Math.abs(a.y - b.y)
}

export function astar(grid: boolean[][], start: Point, goal: Point): Point[] {
  const height = grid.length
  const width = grid[0]?.length ?? 0
  if (
    start.x < 0 ||
    start.y < 0 ||
    goal.x < 0 ||
    goal.y < 0 ||
    start.x >= width ||
    start.y >= height ||
    goal.x >= width ||
    goal.y >= height
  ) {
    return []
  }
  if (!grid[start.y][start.x] || !grid[goal.y][goal.x]) return []

  type Node = { x: number; y: number; g: number; f: number; parent?: Node }
  const open: Node[] = [{ x: start.x, y: start.y, g: 0, f: heuristic(start, goal) }]
  const closed = new Set<string>()
  const key = (x: number, y: number) => `${x},${y}`

  while (open.length) {
    open.sort((a, b) => a.f - b.f)
    const current = open.shift()!
    if (current.x === goal.x && current.y === goal.y) {
      const path: Point[] = []
      let node: Node | undefined = current
      while (node) {
        path.push({ x: node.x, y: node.y })
        node = node.parent
      }
      return path.reverse()
    }
    closed.add(key(current.x, current.y))
    for (const [dx, dy] of [
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ] as const) {
      const nx = current.x + dx
      const ny = current.y + dy
      if (nx < 0 || ny < 0 || nx >= width || ny >= height) continue
      if (!grid[ny][nx] || closed.has(key(nx, ny))) continue
      const g = current.g + 1
      const existing = open.find((n) => n.x === nx && n.y === ny)
      if (!existing || g < existing.g) {
        const next: Node = {
          x: nx,
          y: ny,
          g,
          f: g + heuristic({ x: nx, y: ny }, goal),
          parent: current,
        }
        if (existing) {
          existing.g = g
          existing.f = next.f
          existing.parent = current
        } else open.push(next)
      }
    }
  }
  return []
}