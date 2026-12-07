from __future__ import annotations

from typing import Any

import httpx

from app.providers.base import ChatMessage, ChatResult, LLMProvider, ProviderError


class GeminiProvider(LLMProvider):
    provider_type = "gemini"
    default_base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def chat(
        self,
        messages: list[ChatMessage],
        model: str,
        **kwargs: Any,
    ) -> ChatResult:
        self.ensure_ready()
        system_parts = [m.content for m in messages if m.role == "system"]
        contents = []
        for message in messages:
            if message.role == "system":
                continue
            role = "user" if message.role == "user" else "model"
            contents.append({"role": role, "parts": [{"text": message.content}]})
        if not contents:
            raise ProviderError("invalid_request", "Mindestens eine Nutzernachricht nötig")

        payload: dict[str, Any] = {"contents": contents}
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}
        if "max_tokens" in kwargs:
            payload["generationConfig"] = {"maxOutputTokens": kwargs["max_tokens"]}

        base = (self.base_url or self.default_base_url).rstrip("/")
        url = f"{base}/models/{model}:generateContent"
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    url,
                    params={"key": self.api_key},
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise ProviderError("provider_unreachable", f"Provider nicht erreichbar: {exc}") from exc

        if response.status_code >= 400:
            raise ProviderError(
                "provider_http_error",
                f"Provider-Fehler HTTP {response.status_code}: {response.text[:500]}",
            )

        data = response.json()
        try:
            content = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("provider_invalid_response", "Ungültige Gemini-Antwort") from exc

        usage = data.get("usageMetadata") or {}
        prompt_tokens = int(usage.get("promptTokenCount") or 0)
        completion_tokens = int(usage.get("candidatesTokenCount") or 0)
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
        base = (self.base_url or self.default_base_url).rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{base}/models",
                    params={"key": self.api_key},
                )
        except httpx.HTTPError as exc:
            raise ProviderError("provider_unreachable", f"Provider nicht erreichbar: {exc}") from exc

        if response.status_code >= 400:
            raise ProviderError(
                "provider_http_error",
                f"Modellliste fehlgeschlagen HTTP {response.status_code}",
            )
        data = response.json()
        names = []
        for item in data.get("models") or []:
            name = item.get("name") or ""
            if name.startswith("models/"):
                name = name.split("/", 1)[1]
            if name:
                names.append(name)
        return sorted(set(names))