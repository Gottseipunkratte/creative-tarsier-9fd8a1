#!/usr/bin/env python3
"""Erzeugt einen Preview-Screenshot des Buero-Layouts (prozedural, ohne Fremdassets)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from PIL import Image, ImageDraw, ImageFont

from app.office.layout import DEFAULT_ROOMS, MAP_HEIGHT, MAP_WIDTH, TILE_SIZE, default_furniture_for_room
from app.office.pathfinding import build_walkability


def main() -> None:
    scale = 8  # Preview kleiner als 32px Tiles
    img = Image.new("RGB", (MAP_WIDTH * scale, MAP_HEIGHT * scale), (11, 22, 32))
    draw = ImageDraw.Draw(img)
    furniture = []
    for room in DEFAULT_ROOMS:
        furniture.extend(default_furniture_for_room(room))
    grid = build_walkability(MAP_WIDTH, MAP_HEIGHT, DEFAULT_ROOMS, furniture)

    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            color = (184, 196, 204) if grid[y][x] else (70, 82, 90)
            draw.rectangle(
                [x * scale, y * scale, (x + 1) * scale - 1, (y + 1) * scale - 1],
                fill=color,
            )

    for room in DEFAULT_ROOMS:
        x0, y0 = room["x"] * scale, room["y"] * scale
        x1, y1 = (room["x"] + room["width"]) * scale - 1, (room["y"] + room["height"]) * scale - 1
        hex_color = room["color"].lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.rectangle([x0, y0, x1, y1], fill=(r, g, b, 70), outline=(19, 38, 47, 180))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)
        draw.text((x0 + 2, y0 + 1), room["name"][:18], fill=(19, 38, 47))

    for item in furniture:
        x, y = item["tile_x"] * scale, item["tile_y"] * scale
        colors = {
            "desk": (139, 90, 43),
            "chair": (47, 79, 79),
            "plant": (46, 139, 87),
            "sofa": (178, 34, 34),
            "table": (92, 64, 51),
            "server": (43, 43, 43),
            "shelf": (107, 68, 35),
        }
        draw.rectangle([x + 1, y + 1, x + scale - 2, y + scale - 2], fill=colors.get(item["kind"], (100, 100, 100)))

    # Beispiel-Mitarbeiter
    samples = [(4, 11, (15, 76, 92)), (15, 11, (217, 119, 6)), (26, 11, (46, 139, 87)), (21, 4, (30, 144, 255))]
    for x, y, color in samples:
        cx, cy = x * scale + scale // 2, y * scale + scale // 2
        draw.ellipse([cx - 3, cy - 5, cx + 3, cy + 5], fill=color)
        draw.rectangle([cx - 1, cy - 8, cx + 1, cy - 6], fill=(61, 214, 140))

    out = Path("/opt/cursor/artifacts/office-preview.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    repo_out = Path(__file__).resolve().parents[1] / "docs" / "office-preview.png"
    repo_out.parent.mkdir(parents=True, exist_ok=True)
    img.save(repo_out)
    print(f"wrote {out} and {repo_out}")


if __name__ == "__main__":
    main()