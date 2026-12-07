from __future__ import annotations

from typing import Any

import httpx

from app.providers.base import ChatMessage, ChatResult, LLMProvider, ProviderError


class OpenAICompatibleProvider(LLMProvider):
    """OpenAI Chat Completions API und kompatible Endpunkte (LM Studio, Ollama OpenAI-Modus, etc.)."""

    provider_type = "openai_compatible"
    default_base_url = "https://api.openai.com/v1"

    @property
    def requires_api_key(self) -> bool:
        return self.settings.get("require_api_key", True)

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _url(self, path: str) -> str:
        base = (self.base_url or self.default_base_url).rstrip("/")
        return f"{base}{path}"

    def _serialize_messages(self, messages: list[ChatMessage]) -> list[dict[str, Any]]:
        serialized = []
        for message in messages:
            item: dict[str, Any] = {"role": message.role}
            if message.content is not None:
                item["content"] = message.content
            if message.name:
                item["name"] = message.name
            if message.tool_call_id:
                item["tool_call_id"] = message.tool_call_id
            if message.tool_calls:
                item["tool_calls"] = message.tool_calls
            serialized.append(item)
        return serialized

    async def chat(
        self,
        messages: list[ChatMessage],
        model: str,
        **kwargs: Any,
    ) -> ChatResult:
        self.ensure_ready()
        payload: dict[str, Any] = {
            "model": model,
            "messages": self._serialize_messages(messages),
        }
        if "temperature" in kwargs:
            payload["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            payload["max_tokens"] = kwargs["max_tokens"]
        if kwargs.get("tools"):
            payload["tools"] = kwargs["tools"]
            payload["tool_choice"] = kwargs.get("tool_choice", "auto")

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                response = await client.post(
                    self._url("/chat/completions"),
                    headers=self._headers(),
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
            message = data["choices"][0]["message"]
            content = message.get("content") or ""
            tool_calls = message.get("tool_calls") or []
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("provider_invalid_response", "Ungültige Provider-Antwort") from exc

        usage = data.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
        cost = self.estimate_cost(prompt_tokens, completion_tokens, model)
        return ChatResult(
            content=content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            real_cost_usd=cost,
            model=model,
            tool_calls=list(tool_calls),
            raw=data,
        )

    async def list_models(self) -> list[str]:
        self.ensure_ready()
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(self._url("/models"), headers=self._headers())
        except httpx.HTTPError as exc:
            raise ProviderError("provider_unreachable", f"Provider nicht erreichbar: {exc}") from exc

        if response.status_code >= 400:
            raise ProviderError(
                "provider_http_error",
                f"Modellliste fehlgeschlagen HTTP {response.status_code}",
            )
        data = response.json()
        items = data.get("data") or []
        return sorted({str(item.get("id")) for item in items if item.get("id")})


class OpenAIProvider(OpenAICompatibleProvider):
    provider_type = "openai"
    default_base_url = "https://api.openai.com/v1"


class XAIProvider(OpenAICompatibleProvider):
    provider_type = "xai"
    default_base_url = "https://api.x.ai/v1"


class LMStudioProvider(OpenAICompatibleProvider):
    provider_type = "lm_studio"
    default_base_url = "http://127.0.0.1:1234/v1"

    @property
    def requires_api_key(self) -> bool:
        return False


class OllamaProvider(OpenAICompatibleProvider):
    provider_type = "ollama"
    default_base_url = "http://127.0.0.1:11434/v1"

    @property
    def requires_api_key(self) -> bool:
        return False