from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


class ProviderError(Exception):
    """Fehler beim KI-Provider (nicht konfiguriert, HTTP, etc.)."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


@dataclass
class ChatMessage:
    role: str
    content: str | None = None
    name: str | None = None
    tool_call_id: str | None = None
    tool_calls: list[dict[str, Any]] | None = None


@dataclass
class ChatResult:
    content: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    real_cost_usd: float = 0.0
    model: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)


class LLMProvider(ABC):
    provider_type: str

    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str | None = None,
        settings: dict[str, Any] | None = None,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.settings = settings or {}

    def ensure_ready(self) -> None:
        if self.requires_api_key and not self.api_key:
            raise ProviderError(
                "provider_not_configured",
                "Kein API-Schlüssel konfiguriert. Bitte unter Einstellungen einen Provider hinterlegen.",
            )

    @property
    def requires_api_key(self) -> bool:
        return True

    @abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage],
        model: str,
        **kwargs: Any,
    ) -> ChatResult:
        raise NotImplementedError

    @abstractmethod
    async def list_models(self) -> list[str]:
        raise NotImplementedError

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int, model: str) -> float:
        pricing = self.settings.get("pricing") or {}
        model_pricing = pricing.get(model) or pricing.get("default") or {
            "input_per_1m": 0.0,
            "output_per_1m": 0.0,
        }
        inp = float(model_pricing.get("input_per_1m", 0.0))
        out = float(model_pricing.get("output_per_1m", 0.0))
        return (prompt_tokens / 1_000_000.0) * inp + (completion_tokens / 1_000_000.0) * out