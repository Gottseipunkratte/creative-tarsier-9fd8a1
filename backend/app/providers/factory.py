from __future__ import annotations

from typing import Any

from app.models.enums import ProviderType
from app.providers.anthropic import AnthropicProvider
from app.providers.base import LLMProvider, ProviderError
from app.providers.gemini import GeminiProvider
from app.providers.openai_compatible import (
    LMStudioProvider,
    OllamaProvider,
    OpenAICompatibleProvider,
    OpenAIProvider,
    XAIProvider,
)


_REGISTRY: dict[str, type[LLMProvider]] = {
    ProviderType.OPENAI: OpenAIProvider,
    ProviderType.ANTHROPIC: AnthropicProvider,
    ProviderType.GEMINI: GeminiProvider,
    ProviderType.XAI: XAIProvider,
    ProviderType.OLLAMA: OllamaProvider,
    ProviderType.LM_STUDIO: LMStudioProvider,
    ProviderType.OPENAI_COMPATIBLE: OpenAICompatibleProvider,
}


def list_provider_types() -> list[dict[str, str]]:
    labels = {
        ProviderType.OPENAI: "OpenAI",
        ProviderType.ANTHROPIC: "Anthropic Claude",
        ProviderType.GEMINI: "Google Gemini",
        ProviderType.XAI: "xAI Grok",
        ProviderType.OLLAMA: "Ollama (lokal)",
        ProviderType.LM_STUDIO: "LM Studio (lokal)",
        ProviderType.OPENAI_COMPATIBLE: "OpenAI-kompatibel",
    }
    return [{"type": key, "label": labels[key]} for key in labels]


def build_provider(
    provider_type: str,
    *,
    api_key: str | None,
    base_url: str | None = None,
    settings: dict[str, Any] | None = None,
) -> LLMProvider:
    cls = _REGISTRY.get(provider_type)
    if cls is None:
        raise ProviderError("unknown_provider", f"Unbekannter Provider-Typ: {provider_type}")
    return cls(api_key=api_key, base_url=base_url, settings=settings)