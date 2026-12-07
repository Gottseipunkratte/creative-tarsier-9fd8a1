from __future__ import annotations

from typing import Any

import httpx
from sqlalchemy import select

from app.models.phase2 import McpServer
from app.tools.base import ToolContext, ToolResult


async def mcp_list_servers(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    rows = ctx.db.scalars(select(McpServer).where(McpServer.is_enabled.is_(True))).all()
    return ToolResult(
        ok=True,
        data={
            "servers": [
                {"id": r.id, "name": r.name, "transport": r.transport, "endpoint": r.endpoint}
                for r in rows
            ]
        },
    )


async def mcp_call(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    """Ruft ein MCP-kompatibles JSON-RPC-Tool über HTTP auf."""
    server_id = args.get("server_id")
    server_name = args.get("server_name")
    tool_name = args.get("tool")
    arguments = args.get("arguments") or {}
    if not tool_name:
        return ToolResult(ok=False, error="tool erforderlich")

    server = None
    if server_id is not None:
        server = ctx.db.get(McpServer, int(server_id))
    elif server_name:
        server = ctx.db.scalar(select(McpServer).where(McpServer.name == server_name))
    if server is None or not server.is_enabled:
        return ToolResult(ok=False, error="MCP-Server nicht gefunden oder deaktiviert")
    if server.transport != "http":
        return ToolResult(ok=False, error="Nur HTTP-Transport ist in Phase 2 aktiv")

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(server.endpoint, json=payload)
            data = response.json()
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"MCP-Aufruf fehlgeschlagen: {exc}")

    if "error" in data:
        return ToolResult(ok=False, error=str(data["error"]), data=data)
    return ToolResult(ok=True, data={"result": data.get("result"), "raw": data})