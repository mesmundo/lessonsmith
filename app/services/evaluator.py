"""LLM-as-judge evaluation engine.

Uses an LLM to score generated lesson output against a fixed rubric so the
educator gets a quality signal before using a plan. The evaluator can run on a
different provider/model than the generator (e.g. generate with GPT, review with
Claude) — a deliberate cross-check.
"""
from __future__ import annotations

from ..config import settings
from ..llm import get_provider
from ..prompts import EVALUATION_SYSTEM, build_evaluation_user_prompt
from ..schemas import EVAL_SCHEMA


def evaluate_lesson(
    *,
    provider: str,
    model: str,
    lesson: dict,
    standards: list[dict],
) -> dict:
    """Return a structured evaluation dict (conforms to EVAL_SCHEMA).

    ``passed`` is recomputed from the configured threshold rather than trusting
    the model's boolean, so the pass/fail bar is a product decision.
    """
    llm = get_provider(provider, model)
    user = build_evaluation_user_prompt(lesson=lesson, standards=standards)
    result = llm.complete_json(
        system=EVALUATION_SYSTEM,
        user=user,
        schema=EVAL_SCHEMA,
        schema_name="lesson_evaluation",
        max_tokens=settings.max_tokens,
        context={"lesson": lesson, "standards": standards},
    )
    try:
        overall = float(result.get("overall_score", 0))
    except (TypeError, ValueError):
        overall = 0.0
    result["overall_score"] = round(overall, 1)
    result["passed"] = overall >= settings.pass_threshold
    return result
