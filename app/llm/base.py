"""Provider-agnostic LLM interface.

Both the generation engine and the LLM-as-judge evaluator talk to this
interface, so any provider (Claude, GPT, or the offline demo) is a drop-in
substitute. A provider only has to turn a (system, user, schema) triple into a
validated JSON object.
"""
from __future__ import annotations

import abc


class LLMError(RuntimeError):
    """Raised when a provider call fails or returns unusable output."""


class LLMProvider(abc.ABC):
    #: short identifier, e.g. "anthropic", "openai", "demo"
    name: str

    def __init__(self, model: str) -> None:
        self.model = model

    @abc.abstractmethod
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
        """Return a JSON object conforming to ``schema``.

        ``context`` carries the structured request (topic, grade, standards, …)
        and is used only by the offline demo provider; real providers ignore it.

        Implementations should use the provider's native structured-output
        support so the result is guaranteed to parse and match the schema.
        """
        raise NotImplementedError
