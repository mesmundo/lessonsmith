"""Lesson generation engine."""
from __future__ import annotations

from ..config import settings
from ..llm import get_provider
from ..prompts import GENERATION_SYSTEM, build_generation_user_prompt
from ..schemas import LESSON_SCHEMA


def generate_lesson(
    *,
    provider: str,
    model: str,
    subject: str,
    grade: str,
    topic: str,
    duration_minutes: int,
    goals: str,
    standards: list[dict],
) -> dict:
    """Return a structured lesson dict (conforms to LESSON_SCHEMA)."""
    llm = get_provider(provider, model)
    user = build_generation_user_prompt(
        subject=subject,
        grade=grade,
        topic=topic,
        duration_minutes=duration_minutes,
        goals=goals,
        standards=standards,
    )
    lesson = llm.complete_json(
        system=GENERATION_SYSTEM,
        user=user,
        schema=LESSON_SCHEMA,
        schema_name="lesson_plan",
        max_tokens=settings.max_tokens,
        context={
            "subject": subject,
            "grade": grade,
            "topic": topic,
            "duration_minutes": duration_minutes,
            "standards": standards,
        },
    )
    return lesson
