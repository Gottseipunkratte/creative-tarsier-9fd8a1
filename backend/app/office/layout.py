"""Standard-Buerolayout (Tile-Grid) und Status→Animations-Mapping."""

from __future__ import annotations

from typing import Any

# Top-down Pixel-Buero, ~48x32 Tiles
MAP_WIDTH = 48
MAP_HEIGHT = 32
TILE_SIZE = 32

DEFAULT_ROOMS: list[dict[str, Any]] = [
    {"key": "ceo", "name": "Geschäftsführerbüro", "room_type": "ceo", "x": 1, "y": 1, "width": 8, "height": 7, "color": "#c5d8e0"},
    {"key": "reception", "name": "Empfang", "room_type": "reception", "x": 10, "y": 1, "width": 8, "height": 5, "color": "#e8dcc8"},
    {"key": "meeting_a", "name": "Besprechungsraum A", "room_type": "meeting", "x": 19, "y": 1, "width": 9, "height": 7, "color": "#d5e0f0"},
    {"key": "meeting_b", "name": "Besprechungsraum B", "room_type": "meeting", "x": 29, "y": 1, "width": 9, "height": 7, "color": "#d0d8f2"},
    {"key": "it", "name": "IT / Softwareentwicklung", "room_type": "work", "x": 1, "y": 9, "width": 11, "height": 8, "color": "#d8e8d8"},
    {"key": "marketing", "name": "Marketing / Design", "room_type": "work", "x": 13, "y": 9, "width": 10, "height": 8, "color": "#f0e0d8"},
    {"key": "research", "name": "Forschung", "room_type": "work", "x": 24, "y": 9, "width": 10, "height": 8, "color": "#e0e8f5"},
    {"key": "hr", "name": "Personal", "room_type": "work", "x": 35, "y": 9, "width": 11, "height": 8, "color": "#ebe0f0"},
    {"key": "accounting", "name": "Buchhaltung", "room_type": "work", "x": 1, "y": 18, "width": 10, "height": 7, "color": "#e8e8d0"},
    {"key": "qa", "name": "Qualitätsmanagement", "room_type": "work", "x": 12, "y": 18, "width": 10, "height": 7, "color": "#e0f0e8"},
    {"key": "breakroom", "name": "Pausenraum", "room_type": "break", "x": 23, "y": 18, "width": 8, "height": 7, "color": "#f5e8d0"},
    {"key": "server", "name": "Serverraum", "room_type": "special", "x": 32, "y": 18, "width": 7, "height": 7, "color": "#d0d5e0"},
    {"key": "archive", "name": "Archiv", "room_type": "special", "x": 40, "y": 18, "width": 6, "height": 7, "color": "#e5ddd0"},
    {"key": "open_space", "name": "Arbeitsplätze", "room_type": "work", "x": 39, "y": 1, "width": 7, "height": 7, "color": "#e6edf2"},
]

# work_status (backend) -> visual_activity
STATUS_TO_ACTIVITY: dict[str, str] = {
    "idle": "waiting",
    "working": "working",
    "meeting": "meeting",
    "waiting": "waiting",
    "break": "break",
    "error": "error",
    "stopped": "waiting",
}

# Feinere visuelle Overrides anhand Tool-Namen
TOOL_ACTIVITY_HINTS: dict[str, str] = {
    "files.write": "writing",
    "docs.pdf": "documents",
    "docs.docx": "documents",
    "docs.xlsx": "documents",
    "docs.pptx": "documents",
    "terminal.run": "working",
    "git.commit": "working",
    "web.search": "writing",
    "messenger": "phone",
}


def activity_for_status(work_status: str, last_tool: str | None = None) -> str:
    if last_tool:
        for key, activity in TOOL_ACTIVITY_HINTS.items():
            if last_tool.startswith(key) or key in last_tool:
                return activity
    return STATUS_TO_ACTIVITY.get(work_status, "waiting")


def default_furniture_for_room(room: dict[str, Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    rx, ry = room["x"], room["y"]
    rtype = room["room_type"]
    if rtype in {"work", "ceo"}:
        for i in range(min(3, max(1, room["width"] // 3))):
            items.append(
                {
                    "kind": "desk",
                    "label": f"Schreibtisch {i + 1}",
                    "tile_x": rx + 2 + i * 3,
                    "tile_y": ry + 2,
                    "blocking": True,
                }
            )
            items.append(
                {
                    "kind": "chair",
                    "label": f"Stuhl {i + 1}",
                    "tile_x": rx + 2 + i * 3,
                    "tile_y": ry + 3,
                    "blocking": False,
                }
            )
        items.append({"kind": "plant", "label": "Pflanze", "tile_x": rx + room["width"] - 2, "tile_y": ry + 1, "blocking": True})
    elif rtype == "meeting":
        items.append(
            {
                "kind": "table",
                "label": "Konferenztisch",
                "tile_x": rx + room["width"] // 2 - 1,
                "tile_y": ry + room["height"] // 2 - 1,
                "blocking": True,
            }
        )
        for i in range(4):
            items.append(
                {
                    "kind": "chair",
                    "label": f"Sitz {i + 1}",
                    "tile_x": rx + 2 + (i % 2) * (room["width"] - 4),
                    "tile_y": ry + 2 + (i // 2) * (room["height"] - 4),
                    "blocking": False,
                }
            )
    elif rtype == "break":
        items.append({"kind": "sofa", "label": "Sofa", "tile_x": rx + 2, "tile_y": ry + 3, "blocking": True})
        items.append({"kind": "plant", "label": "Pflanze", "tile_x": rx + 5, "tile_y": ry + 2, "blocking": True})
    elif rtype == "special" and room["key"] == "server":
        for i in range(3):
            items.append(
                {
                    "kind": "server",
                    "label": f"Rack {i + 1}",
                    "tile_x": rx + 2 + i * 2,
                    "tile_y": ry + 2,
                    "blocking": True,
                }
            )
    elif rtype == "special" and room["key"] == "archive":
        for i in range(3):
            items.append(
                {
                    "kind": "shelf",
                    "label": f"Regal {i + 1}",
                    "tile_x": rx + 1 + i * 2,
                    "tile_y": ry + 1,
                    "blocking": True,
                }
            )
    elif rtype == "reception":
        items.append({"kind": "desk", "label": "Empfangstheke", "tile_x": rx + 3, "tile_y": ry + 2, "blocking": True})
    return items