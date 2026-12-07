from __future__ import annotations

from typing import Any
from urllib.parse import quote_plus

import httpx

from app.security.prompt_guard import wrap_tool_external_payload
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
    data = wrap_tool_external_payload(
        {
            "status_code": response.status_code,
            "url": str(response.url),
            "content_type": response.headers.get("content-type"),
            "body": content,
        },
        source=str(response.url),
    )
    return ToolResult(
        ok=response.status_code < 400,
        data=data,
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
    payload = wrap_tool_external_payload({"query": query, "results": results}, source="web.search")
    return ToolResult(ok=True, data=payload)


def web_publish(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    """Externe Veröffentlichung – nur nach Freigabe; danach Webhook wenn konfiguriert."""
    from app.integrations.outbound import publish_webhook

    target = args.get("url") or args.get("target")
    content = args.get("content") or args.get("body") or ""
    if not target:
        return ToolResult(ok=False, error="url/target erforderlich")
    result = publish_webhook(ctx.db, url=str(target), content=str(content))
    return ToolResult(ok=bool(result.get("published")), data=result, error=result.get("error") or result.get("note") if not result.get("published") else None)


def messenger_external(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    """Echte externe Nachrichten – SMTP/Webhook nach Freigabe, sonst ehrlich 'not_configured'."""
    from app.integrations.outbound import send_external_message

    to = args.get("to") or args.get("recipient")
    body = args.get("body") or args.get("message") or ""
    if not to:
        return ToolResult(ok=False, error="Empfänger (to) erforderlich")
    result = send_external_message(
        ctx.db,
        to=str(to),
        body=str(body),
        subject=str(args.get("subject") or "Nachricht aus Virtueller KI-Firma"),
    )
    return ToolResult(
        ok=bool(result.get("sent")),
        data=result,
        error=None if result.get("sent") else (result.get("error") or result.get("note")),
    )


def billing_spend(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    """Kostenpflichtige Aktion – nach Freigabe im lokalen Kosten-Ledger verbuchen (kein Payment-Provider)."""
    from app.integrations.outbound import record_billing_spend

    amount = float(args.get("amount_usd") or 0)
    reason = str(args.get("reason") or "kostenpflichtige Aktion")
    if amount <= 0:
        return ToolResult(ok=False, error="amount_usd > 0 erforderlich")
    result = record_billing_spend(ctx.db, amount_usd=amount, reason=reason)
    return ToolResult(ok=True, data=result)