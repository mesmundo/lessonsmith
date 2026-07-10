"""JSON Schemas shared by the generation and evaluation engines.

These are written to satisfy *both* Anthropic structured outputs
(``output_config.format``) and OpenAI strict ``json_schema`` mode, so every
object sets ``additionalProperties: false`` and lists every property in
``required`` (strict mode forbids optional keys). Fields that may be empty are
still required — the model returns an empty string/array instead of omitting.
"""
from __future__ import annotations


def _str_array(desc: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": desc}


LESSON_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "title": {"type": "string", "description": "Concise, teacher-facing lesson title"},
        "summary": {"type": "string", "description": "2–3 sentence overview for the teacher"},
        "grade": {"type": "string"},
        "subject": {"type": "string"},
        "duration_minutes": {"type": "integer"},
        "learning_objectives": _str_array(
            "Measurable objectives; each starts with an observable verb"
        ),
        "standards_alignment": {
            "type": "array",
            "description": "One entry per aligned standard code the teacher selected",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "code": {"type": "string"},
                    "explanation": {
                        "type": "string",
                        "description": "How this lesson advances the standard",
                    },
                },
                "required": ["code", "explanation"],
            },
        },
        "materials": _str_array("Materials and resources the teacher needs"),
        "vocabulary": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "term": {"type": "string"},
                    "definition": {"type": "string"},
                },
                "required": ["term", "definition"],
            },
        },
        "lesson_flow": {
            "type": "array",
            "description": "Ordered lesson phases (warm-up → direct instruction → practice → closure)",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "phase": {"type": "string"},
                    "duration_minutes": {"type": "integer"},
                    "description": {"type": "string"},
                },
                "required": ["phase", "duration_minutes", "description"],
            },
        },
        "differentiation": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "support": _str_array("Scaffolds for students who need support"),
                "extension": _str_array("Extensions for advanced students"),
            },
            "required": ["support", "extension"],
        },
        "assessment": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "formative": _str_array("In-lesson checks for understanding"),
                "summative": {"type": "string", "description": "End-of-lesson assessment"},
            },
            "required": ["formative", "summative"],
        },
        "homework": {"type": "string"},
    },
    "required": [
        "title",
        "summary",
        "grade",
        "subject",
        "duration_minutes",
        "learning_objectives",
        "standards_alignment",
        "materials",
        "vocabulary",
        "lesson_flow",
        "differentiation",
        "assessment",
        "homework",
    ],
}


# Rubric dimensions the LLM judge scores (1–5 each).
EVAL_DIMENSIONS: list[str] = [
    "Standards Alignment",
    "Age Appropriateness",
    "Completeness & Structure",
    "Clarity & Usability",
    "Engagement",
    "Assessment Quality",
]


EVAL_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "overall_score": {
            "type": "number",
            "description": "Holistic quality score from 0 to 100",
        },
        "passed": {
            "type": "boolean",
            "description": "Whether the lesson meets the quality bar for classroom use",
        },
        "summary": {
            "type": "string",
            "description": "2–3 sentence verdict for the teacher",
        },
        "dimensions": {
            "type": "array",
            "description": "One entry per rubric dimension",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "name": {"type": "string"},
                    "score": {"type": "number", "description": "1 (poor) to 5 (excellent)"},
                    "rationale": {"type": "string"},
                    "suggestions": _str_array("Concrete improvements, if any"),
                },
                "required": ["name", "score", "rationale", "suggestions"],
            },
        },
    },
    "required": ["overall_score", "passed", "summary", "dimensions"],
}
