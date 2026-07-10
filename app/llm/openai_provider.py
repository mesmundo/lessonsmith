"""GPT provider via the official OpenAI SDK.

Uses strict ``json_schema`` response formatting for guaranteed schema-valid
output. Works with gpt-4o / gpt-4o-mini / gpt-4.1 and newer.
"""
from __future__ import annotations

import json

import openai

from ..config import settings
from .base import LLMError, LLMProvider


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, model: str) -> None:
        super().__init__(model)
        if not settings.openai_api_key:
            raise LLMError("OPENAI_API_KEY is not set")
        self._client = openai.OpenAI(api_key=settings.openai_api_key)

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
            resp = self._client.chat.completions.create(
                model=self.model,
                max_completion_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema_name,
                        "schema": schema,
                        "strict": True,
                    },
                },
            )
        except openai.OpenAIError as exc:
            raise LLMError(f"OpenAI API error: {exc}") from exc

        choice = resp.choices[0]
        if choice.finish_reason == "content_filter":
            raise LLMError("OpenAI refused to generate this content.")
        content = choice.message.content or ""
        if not content:
            raise LLMError("OpenAI returned an empty response.")
        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise LLMError(f"OpenAI returned invalid JSON: {exc}") from exc
