"""Provider factory — resolve a provider name + model to an LLMProvider."""
from __future__ import annotations

from .base import LLMError, LLMProvider
from .demo_provider import DemoProvider


def get_provider(name: str, model: str) -> LLMProvider:
    name = (name or "").lower()
    if name == "anthropic":
        from .anthropic_provider import AnthropicProvider

        return AnthropicProvider(model)
    if name == "openai":
        from .openai_provider import OpenAIProvider

        return OpenAIProvider(model)
    if name == "demo":
        return DemoProvider(model)
    raise LLMError(f"Unknown provider: {name!r}")
