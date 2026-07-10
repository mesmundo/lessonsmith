"""Claude provider via the official Anthropic SDK.

Uses structured outputs (``output_config.format``) so the response is a single
text block containing schema-valid JSON. Supported on Opus 4.8, Sonnet 5, and
Haiku 4.5 (the models Lessonsmith ships by default).
"""
from __future__ import annotations

import json

import anthropic

from ..config import settings
from .base import LLMError, LLMProvider


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, model: str) -> None:
        super().__init__(model)
        if not settings.anthropic_api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def complete_json(
        self,
        *,
        system: str,
        user: str,
        schema: dict,
        schema_name: str,
        max_tokens: int = 8000,
        context: dict | None = None,
    ) -> dict:
        try:
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"format": {"type": "json_schema", "schema": schema}},
            )
        except anthropic.APIError as exc:  # network / auth / rate-limit / bad request
            raise LLMError(f"Anthropic API error: {exc}") from exc

        if resp.stop_reason == "refusal":
            raise LLMError("Claude refused to generate this content.")

        text = next((b.text for b in resp.content if b.type == "text"), "")
        if not text:
            raise LLMError("Claude returned an empty response.")
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMError(f"Claude returned invalid JSON: {exc}") from exc
