"""Runtime configuration, loaded from environment variables.

All secrets and deployment-specific values come from the environment so the same
code runs locally (SQLite, no keys) and on Render + Neon (Postgres, real keys).
"""
from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _normalize_db_url(url: str) -> str:
    """Neon/Render hand out ``postgres://`` or ``postgresql://`` URLs; SQLAlchemy
    needs an explicit driver. Pin psycopg (v3) which is what we ship."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


class Settings:
    def __init__(self) -> None:
        self.database_url = _normalize_db_url(
            os.getenv("DATABASE_URL", "sqlite:///./lessonsmith.db")
        )
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")

        # A lesson "passes" quality review at or above this 0–100 score.
        self.pass_threshold = float(os.getenv("LESSONSMITH_PASS_THRESHOLD", "75"))

        # Selectable models per provider (LLM flexibility is a core requirement).
        self.claude_models = _split(
            os.getenv(
                "LESSONSMITH_CLAUDE_MODELS",
                "claude-opus-4-8,claude-sonnet-5,claude-haiku-4-5",
            )
        )
        self.openai_models = _split(
            os.getenv("LESSONSMITH_OPENAI_MODELS", "gpt-4o,gpt-4o-mini,gpt-4.1")
        )
        self.max_tokens = int(os.getenv("LESSONSMITH_MAX_TOKENS", "8000"))

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    def available_providers(self) -> list[str]:
        providers = []
        if self.anthropic_api_key:
            providers.append("anthropic")
        if self.openai_api_key:
            providers.append("openai")
        # Demo provider is always available so the app runs before keys are wired.
        providers.append("demo")
        return providers

    def models_for(self, provider: str) -> list[str]:
        if provider == "anthropic":
            return self.claude_models
        if provider == "openai":
            return self.openai_models
        return ["demo"]


settings = Settings()
