"""System prompts and prompt builders for generation and evaluation."""
from __future__ import annotations

GENERATION_SYSTEM = """You are Lessonsmith, an expert instructional designer who writes \
classroom-ready lesson plans for US K-12 teachers.

Principles:
- Write for a real teacher who will run this lesson tomorrow. Be specific and practical.
- Every learning objective must be observable and measurable (use verbs like "identify",
  "compare", "construct" — not "understand").
- Align the lesson tightly to the provided US standards. For each selected standard,
  explain concretely how the lesson advances it.
- Make the lesson developmentally appropriate for the stated grade level.
- The sum of lesson_flow phase durations should approximately equal the total duration.
- Include meaningful differentiation and both formative and summative assessment.

Return only the structured lesson object."""


EVALUATION_SYSTEM = """You are a meticulous instructional-quality reviewer for US K-12 \
lesson plans. A teacher will rely on your review to decide whether a plan is ready for \
the classroom.

Score each rubric dimension from 1 (poor) to 5 (excellent):
- Standards Alignment: Does the lesson genuinely advance the cited standards?
- Age Appropriateness: Is it developmentally suitable for the grade?
- Completeness & Structure: Objectives, flow, materials, assessment all present and coherent?
- Clarity & Usability: Could a teacher run this without guessing?
- Engagement: Will it hold students' attention and promote active learning?
- Assessment Quality: Do the assessments actually measure the objectives?

Then give an overall_score from 0 to 100 and a passed boolean. Be honest and specific;
where a dimension loses points, give concrete, actionable suggestions. Return only the
structured evaluation object."""


def build_generation_user_prompt(
    *,
    subject: str,
    grade: str,
    topic: str,
    duration_minutes: int,
    goals: str,
    standards: list[dict],
) -> str:
    lines = [
        f"Subject: {subject}",
        f"Grade level: {grade}",
        f"Lesson topic: {topic}",
        f"Total duration: {duration_minutes} minutes",
    ]
    if goals.strip():
        lines.append(f"Teacher's goals / notes: {goals.strip()}")
    if standards:
        lines.append("\nAlign to these US standards:")
        for s in standards:
            lines.append(f"  - {s['code']} ({s['framework']}): {s['description']}")
    else:
        lines.append("\nNo specific standards were selected; choose an age-appropriate scope.")
    lines.append("\nWrite the complete lesson plan.")
    return "\n".join(lines)


def build_evaluation_user_prompt(*, lesson: dict, standards: list[dict]) -> str:
    import json

    parts = ["Review this lesson plan:\n", json.dumps(lesson, indent=2)]
    if standards:
        parts.append("\n\nIt claims alignment to these standards:")
        for s in standards:
            parts.append(f"\n  - {s['code']}: {s['description']}")
    parts.append("\n\nProduce your structured evaluation.")
    return "".join(parts)
