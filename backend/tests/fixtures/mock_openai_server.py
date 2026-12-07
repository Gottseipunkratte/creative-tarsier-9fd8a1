"""
TEST-FIXTURE ONLY – lokaler OpenAI-kompatibler Mock-Server.

Kennzeichnung: Dieser Code dient ausschließlich automatisierten Tests.
Er darf niemals in Produktivpfade (`app/`) importiert oder deployed werden.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class _Handler(BaseHTTPRequestHandler):
    server: "MockOpenAIServer"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        return

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/v1/models"):
            self._json(
                200,
                {
                    "object": "list",
                    "data": [
                        {"id": "mock-model", "object": "model"},
                        {"id": "mock-model-fast", "object": "model"},
                    ],
                },
            )
            return
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            payload = {}

        if self.path.startswith("/v1/chat/completions"):
            self.server.request_count += 1
            messages = payload.get("messages") or []
            tools = payload.get("tools") or []
            has_tool_result = any(m.get("role") == "tool" for m in messages)
            user_text = ""
            for msg in messages:
                if msg.get("role") == "user":
                    user_text = msg.get("content") or ""

            # Phase-2: bei Tools und Auftrag „schreibe Datei“ einmal tool_call liefern
            if tools and not has_tool_result and (
                "datei" in user_text.lower()
                or "file" in user_text.lower()
                or "TOOL_WRITE" in user_text
            ):
                self._json(
                    200,
                    {
                        "id": "chatcmpl-tool",
                        "object": "chat.completion",
                        "model": payload.get("model") or "mock-model",
                        "choices": [
                            {
                                "index": 0,
                                "message": {
                                    "role": "assistant",
                                    "content": None,
                                    "tool_calls": [
                                        {
                                            "id": "call_files_write",
                                            "type": "function",
                                            "function": {
                                                "name": "files_write",
                                                "arguments": json.dumps(
                                                    {
                                                        "path": "ergebnis.txt",
                                                        "content": "Echtes Testergebnis aus Tool-Schleife",
                                                    }
                                                ),
                                            },
                                        }
                                    ],
                                },
                                "finish_reason": "tool_calls",
                            }
                        ],
                        "usage": {
                            "prompt_tokens": 20,
                            "completion_tokens": 10,
                            "total_tokens": 30,
                        },
                    },
                )
                return

            content = (
                "[TEST-MOCK] Arbeitsergebnis für: "
                + (user_text[:120] if user_text else "ohne Inhalt")
            )
            if has_tool_result:
                content = (
                    "[TEST-MOCK] Aufgabe mit Tools abgeschlossen. "
                    "Datei wurde im Arbeitsbereich geschrieben."
                )
            self._json(
                200,
                {
                    "id": "chatcmpl-test",
                    "object": "chat.completion",
                    "model": payload.get("model") or "mock-model",
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": content},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {
                        "prompt_tokens": 12,
                        "completion_tokens": 24,
                        "total_tokens": 36,
                    },
                },
            )
            return
        self._json(404, {"error": "not found"})


class MockOpenAIServer(ThreadingHTTPServer):
    """Lokaler OpenAI-kompatibler Mock für pytest."""

    def __init__(self, host: str = "127.0.0.1", port: int = 0) -> None:
        super().__init__((host, port), _Handler)
        self.request_count = 0

    @property
    def base_url(self) -> str:
        host, port = self.server_address
        return f"http://{host}:{port}/v1"