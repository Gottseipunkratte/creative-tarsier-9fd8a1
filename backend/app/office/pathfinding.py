"""A*-Wegfindung auf einem Grid (walkable=True). Rein testbar ohne Phaser."""

from __future__ import annotations

import heapq
from typing import Iterable


Grid = list[list[bool]]  # True = begehbar


def neighbors(x: int, y: int, width: int, height: int) -> Iterable[tuple[int, int]]:
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < width and 0 <= ny < height:
            yield nx, ny


def heuristic(ax: int, ay: int, bx: int, by: int) -> float:
    return abs(ax - bx) + abs(ay - by)


def astar(grid: Grid, start: tuple[int, int], goal: tuple[int, int]) -> list[tuple[int, int]]:
    width = len(grid[0]) if grid else 0
    height = len(grid)
    sx, sy = start
    gx, gy = goal
    if not (0 <= sx < width and 0 <= sy < height and 0 <= gx < width and 0 <= gy < height):
        return []
    if not grid[sy][sx] or not grid[gy][gx]:
        return []

    open_heap: list[tuple[float, float, tuple[int, int]]] = []
    heapq.heappush(open_heap, (heuristic(sx, sy, gx, gy), 0.0, (sx, sy)))
    came_from: dict[tuple[int, int], tuple[int, int] | None] = {(sx, sy): None}
    g_score: dict[tuple[int, int], float] = {(sx, sy): 0.0}

    while open_heap:
        _, cost, current = heapq.heappop(open_heap)
        if current == (gx, gy):
            path: list[tuple[int, int]] = []
            node: tuple[int, int] | None = current
            while node is not None:
                path.append(node)
                node = came_from[node]
            path.reverse()
            return path
        cx, cy = current
        for nx, ny in neighbors(cx, cy, width, height):
            if not grid[ny][nx]:
                continue
            tentative = cost + 1.0
            neighbor = (nx, ny)
            if tentative < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative
                f = tentative + heuristic(nx, ny, gx, gy)
                heapq.heappush(open_heap, (f, tentative, neighbor))
    return []


def build_walkability(
    width: int,
    height: int,
    rooms: list[dict],
    furniture: list[dict],
) -> Grid:
    """Korridor/Raum-Innen begehbar; Moebel mit blocking=True gesperrt; Aussenwand gesperrt."""
    grid = [[False for _ in range(width)] for _ in range(height)]
    # Gaenge zuerst
    for y in range(height):
        for x in range(width):
            if y in {8, 17} and 1 <= x <= width - 2:
                grid[y][x] = True
            if x in {9, 18, 28, 34} and 1 <= y <= height - 2:
                grid[y][x] = True
    for room in rooms:
        x0, y0 = int(room["x"]), int(room["y"])
        x1, y1 = x0 + int(room["width"]), y0 + int(room["height"])
        for y in range(max(0, y0), min(height, y1)):
            for x in range(max(0, x0), min(width, x1)):
                # Innenraum (1 Tile Wandrahmen)
                if x0 < x < x1 - 1 and y0 < y < y1 - 1:
                    grid[y][x] = True
        # Tueren zu angrenzenden Gaengen
        door_x0 = x0 + max(1, room["width"] // 2 - 1)
        door_x1 = door_x0 + 1
        if y0 - 1 >= 0:
            for x in range(door_x0, door_x1 + 1):
                if 0 <= x < width:
                    grid[y0][x] = True
                    if y0 - 1 >= 0:
                        grid[y0 - 1][x] = True
        if y1 < height:
            for x in range(door_x0, door_x1 + 1):
                if 0 <= x < width:
                    grid[y1 - 1][x] = True
                    if y1 < height:
                        grid[y1][x] = True
    for y in range(height):
        for x in range(width):
            if x in {0} or y in {0, height - 1} or x == width - 1:
                grid[y][x] = False
    for item in furniture:
        if not item.get("blocking", True):
            continue
        tx, ty = int(item["tile_x"]), int(item["tile_y"])
        if 0 <= tx < width and 0 <= ty < height:
            grid[ty][tx] = False
    return grid