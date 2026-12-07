from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import httpx

from app.config import get_settings
from app.sandbox.executor import resolve_safe_path, workspace_root
from app.tools.base import ToolContext, ToolResult


def image_generate(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    """Bild über konfigurierte Image-API (OpenAI-kompatibel / MCP-Proxy) erzeugen – Freigabe nötig."""
    prompt = args.get("prompt")
    if not prompt:
        return ToolResult(ok=False, error="prompt erforderlich")
    out_path = str(args.get("path") or "design/generated.png")
    settings = get_settings()
    # Provider-Settings aus SystemSetting oder Argumenten
    from app.models.entities import SystemSetting

    url_row = ctx.db.get(SystemSetting, "image_api_url")
    api_url = args.get("api_url") or (url_row.value if url_row else None)
    api_key_setting = ctx.db.get(SystemSetting, "image_api_key")
    api_key = args.get("api_key") or (api_key_setting.value if api_key_setting else None)
    if not api_url:
        # Ehrlicher Fallback: lokal Platzhalter-PNG schreiben (kein Fake-KI-Bildinhalt behaupten)
        path = resolve_safe_path(ctx.employee.id, out_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Minimales 1x1 PNG
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO5W2XQAAAAASUVORK5CYII="
        )
        path.write_bytes(png)
        meta = {
            "path": out_path,
            "generated": False,
            "reason": "image_api_not_configured",
            "note": "Kein image_api_url konfiguriert – Platzhalterdatei geschrieben. "
            "Setze SystemSetting image_api_url (+ optional image_api_key) für echte Bild-APIs.",
            "prompt": prompt,
        }
        path.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        return ToolResult(ok=True, data=meta)

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {
        "model": args.get("model") or "dall-e-3",
        "prompt": str(prompt),
        "n": 1,
        "size": args.get("size") or "1024x1024",
        "response_format": "b64_json",
    }
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(str(api_url), headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"Bild-API Fehler: {exc}")

    b64 = None
    try:
        b64 = data["data"][0]["b64_json"]
    except Exception:
        return ToolResult(ok=False, error="Unerwartete Bild-API-Antwort", data={"raw_keys": list(data)})
    path = resolve_safe_path(ctx.employee.id, out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(b64))
    return ToolResult(ok=True, data={"path": out_path, "generated": True, "bytes": path.stat().st_size})


def discord_bot_scaffold(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    """Legt eine Discord-Bot-Projektvorlage im Arbeitsbereich an (echtes Scaffolding)."""
    name = str(args.get("name") or "discord-bot").replace("..", "").replace("/", "-")
    root = workspace_root(ctx.employee.id) / "templates" / name
    root.mkdir(parents=True, exist_ok=True)
    (root / "bot.py").write_text(
        '''"""Discord-Bot Vorlage – Token nur über Umgebungsvariable DISCORD_TOKEN."""
from __future__ import annotations

import os

try:
    import discord
    from discord.ext import commands
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Bitte 'discord.py' installieren") from exc

TOKEN = os.environ.get("DISCORD_TOKEN")
if not TOKEN:
    raise SystemExit("DISCORD_TOKEN fehlt")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready() -> None:
    print(f"Bereit als {bot.user}")


@bot.command()
async def ping(ctx: commands.Context) -> None:
    await ctx.send("pong")


if __name__ == "__main__":
    bot.run(TOKEN)
''',
        encoding="utf-8",
    )
    (root / "requirements.txt").write_text("discord.py>=2.3.0\n", encoding="utf-8")
    (root / "README.md").write_text(
        f"# {name}\n\n```bash\npip install -r requirements.txt\nexport DISCORD_TOKEN=...\npython bot.py\n```\n",
        encoding="utf-8",
    )
    (root / ".env.example").write_text("DISCORD_TOKEN=\n", encoding="utf-8")
    return ToolResult(
        ok=True,
        data={
            "path": f"templates/{name}",
            "files": ["bot.py", "requirements.txt", "README.md", ".env.example"],
            "note": "Vorlage erzeugt – kein Bot gestartet, kein Token gespeichert.",
        },
    )
