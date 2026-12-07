from __future__ import annotations

from typing import Any
from urllib.parse import quote_plus

import httpx

from app.tools.base import ToolContext, ToolResult


async def web_fetch(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    url = args.get("url")
    if not url or not isinstance(url, str):
        return ToolResult(ok=False, error="url erforderlich")
    if not url.startswith(("http://", "https://")):
        return ToolResult(ok=False, error="Nur http/https erlaubt")
    max_bytes = int(args.get("max_bytes") or 100_000)
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            response = await client.get(url)
    except httpx.HTTPError as exc:
        return ToolResult(ok=False, error=f"HTTP-Fehler: {exc}")
    content = response.text[:max_bytes]
    return ToolResult(
        ok=response.status_code < 400,
        data={
            "status_code": response.status_code,
            "url": str(response.url),
            "content_type": response.headers.get("content-type"),
            "body": content,
        },
        error=None if response.status_code < 400 else f"HTTP {response.status_code}",
    )


async def web_search(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    """Echte HTTP-Suche über DuckDuckGo Instant Answer API (kein API-Schlüssel)."""
    query = args.get("query")
    if not query:
        return ToolResult(ok=False, error="query erforderlich")
    url = f"https://api.duckduckgo.com/?q={quote_plus(str(query))}&format=json&no_html=1&skip_disambig=1"
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            response = await client.get(url)
            data = response.json()
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"Suche fehlgeschlagen: {exc}")

    results = []
    if data.get("AbstractText"):
        results.append(
            {
                "title": data.get("Heading") or query,
                "snippet": data.get("AbstractText"),
                "url": data.get("AbstractURL"),
            }
        )
    for topic in data.get("RelatedTopics") or []:
        if isinstance(topic, dict) and topic.get("Text"):
            results.append(
                {
                    "title": (topic.get("Text") or "")[:80],
                    "snippet": topic.get("Text"),
                    "url": topic.get("FirstURL"),
                }
            )
        if len(results) >= 8:
            break
    return ToolResult(ok=True, data={"query": query, "results": results})