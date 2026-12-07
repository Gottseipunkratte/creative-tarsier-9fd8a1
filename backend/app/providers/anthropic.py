from __future__ import annotations

from typing import Any

import httpx

from app.providers.base import ChatMessage, ChatResult, LLMProvider, ProviderError


class AnthropicProvider(LLMProvider):
    provider_type = "anthropic"
    default_base_url = "https://api.anthropic.com"

    async def chat(
        self,
        messages: list[ChatMessage],
        model: str,
        **kwargs: Any,
    ) -> ChatResult:
        self.ensure_ready()
        system_parts = [m.content for m in messages if m.role == "system"]
        chat_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in {"user", "assistant"}
        ]
        if not chat_messages:
            raise ProviderError("invalid_request", "Mindestens eine Nutzer-/Assistentennachricht nötig")

        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": kwargs.get("max_tokens", 2048),
            "messages": chat_messages,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)

        headers = {
            "content-type": "application/json",
            "x-api-key": self.api_key or "",
            "anthropic-version": "2023-06-01",
        }
        base = (self.base_url or self.default_base_url).rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(f"{base}/v1/messages", headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise ProviderError("provider_unreachable", f"Provider nicht erreichbar: {exc}") from exc

        if response.status_code >= 400:
            raise ProviderError(
                "provider_http_error",
                f"Provider-Fehler HTTP {response.status_code}: {response.text[:500]}",
            )

        data = response.json()
        blocks = data.get("content") or []
        text_parts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
        content = "\n".join(text_parts)
        usage = data.get("usage") or {}
        prompt_tokens = int(usage.get("input_tokens") or 0)
        completion_tokens = int(usage.get("output_tokens") or 0)
        return ChatResult(
            content=content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            real_cost_usd=self.estimate_cost(prompt_tokens, completion_tokens, model),
            model=model,
            raw=data,
        )

    async def list_models(self) -> list[str]:
        self.ensure_ready()
        # Anthropic hat keinen öffentlichen Models-Endpoint in allen Konten;
        # bekannte Modelle + optionale Settings.
        defaults = self.settings.get("models") or [
            "claude-3-5-sonnet-latest",
            "claude-3-5-haiku-latest",
            "claude-3-opus-latest",
        ]
        return list(defaults)