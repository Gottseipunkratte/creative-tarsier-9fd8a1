from app.office.layout import activity_for_status
from app.office.pathfinding import astar, build_walkability
from app.office.layout import DEFAULT_ROOMS, default_furniture_for_room, MAP_HEIGHT, MAP_WIDTH


def test_activity_mapping():
    assert activity_for_status("working") == "working"
    assert activity_for_status("idle") == "waiting"
    assert activity_for_status("working", "files.write") == "writing"
    assert activity_for_status("working", "docs.docx") == "documents"


def test_astar_and_walkability():
    rooms = DEFAULT_ROOMS
    furniture = []
    for room in rooms:
        furniture.extend(default_furniture_for_room(room))
    grid = build_walkability(MAP_WIDTH, MAP_HEIGHT, rooms, furniture)
    # Start/Ziel innerhalb IT-Raum Innenbereich
    it = next(r for r in rooms if r["key"] == "it")
    start = (it["x"] + 2, it["y"] + 2)
    # Gang
    goal = (10, 8)
    # Sicherstellen Start begehbar; sonst benachbartes Tile
    if not grid[start[1]][start[0]]:
        start = (it["x"] + 3, it["y"] + 3)
    if not grid[goal[1]][goal[0]]:
        goal = (11, 8)
    path = astar(grid, start, goal)
    assert path, "A* sollte einen Weg finden"
    assert path[0] == start
    assert path[-1] == goal


def test_office_layout_api(client):
    layout = client.get("/api/office/layout")
    assert layout.status_code == 200
    body = layout.json()
    assert body["map"]["width"] == 48
    assert len(body["rooms"]) >= 13
    assert "walkability" in body

    status = client.get("/api/office/status-map")
    assert status.status_code == 200
    assert status.json()["status_to_activity"]["meeting"] == "meeting"


def test_create_custom_room_and_path(client):
    created = client.post(
        "/api/office/rooms",
        json={
            "key": "lab_x",
            "name": "Labor X",
            "room_type": "work",
            "x": 18,
            "y": 26,
            "width": 6,
            "height": 4,
            "with_furniture": True,
        },
    )
    assert created.status_code == 201
    path = client.post(
        "/api/office/path",
        json={"start_x": 3, "start_y": 8, "goal_x": 12, "goal_y": 8},
    )
    assert path.status_code == 200
    assert path.json()["found"] is True


def test_meeting_flow_without_provider(client):
    emp = client.post(
        "/api/employees",
        json={"first_name": "Mia", "last_name": "Meet", "personality": "direkt", "position": "Lead"},
    ).json()
    meeting = client.post(
        "/api/meetings",
        json={
            "title": "Sprint-Review",
            "topic": "Was schaffen wir diese Woche?",
            "participant_keys": [f"employee:{emp['id']}"],
        },
    )
    assert meeting.status_code == 201
    mid = meeting.json()["id"]

    started = client.post(f"/api/meetings/{mid}/start")
    assert started.status_code == 200
    assert started.json()["status"] == "laufend"

    # Presence sollte meeting sein
    layout = client.get("/api/office/layout").json()
    presence = next(e for e in layout["employees"] if e["id"] == emp["id"])["presence"]
    assert presence["visual_activity"] == "meeting"

    discussed = client.post(f"/api/meetings/{mid}/discuss")
    assert discussed.status_code == 200
    assert len(discussed.json()["messages"]) >= 1

    client.post(f"/api/meetings/{mid}/messages", json={"body": "Bitte priorisieren."})
    vote = client.post(
        f"/api/meetings/{mid}/votes",
        json={"question": "Plan freigeben?", "options": ["Ja", "Nein"]},
    ).json()
    ballot = client.post(
        f"/api/meetings/votes/{vote['id']}/ballot",
        json={"participant_key": "ceo", "option": "Ja"},
    )
    assert ballot.status_code == 200

    client.post(f"/api/meetings/{mid}/decide", json={"decisions": ["Prioritaet A umsetzen"]})
    finished = client.post(f"/api/meetings/{mid}/finish?create_tasks=true")
    assert finished.status_code == 200
    assert finished.json()["task_ids"]
    detail = client.get(f"/api/meetings/{mid}").json()
    assert detail["status"] == "abgeschlossen"
    assert detail["protocol"]