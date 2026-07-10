"""ORM models: Standard, LessonPlan, Evaluation."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Standard(Base):
    """A single US educational standard (Common Core, NGSS, or state framework).

    The schema is framework-agnostic on purpose: the demo seeds a representative
    subset, but the same table scales to the full national corpus.
    """

    __tablename__ = "standards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    framework: Mapped[str] = mapped_column(String(64), index=True)  # e.g. "Common Core Math"
    subject: Mapped[str] = mapped_column(String(64), index=True)    # e.g. "Mathematics"
    grade: Mapped[str] = mapped_column(String(32), index=True)      # e.g. "5", "K", "9-10"
    code: Mapped[str] = mapped_column(String(64), index=True)       # e.g. "CCSS.MATH.5.NBT.A.1"
    description: Mapped[str] = mapped_column(Text)

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "framework": self.framework,
            "subject": self.subject,
            "grade": self.grade,
            "code": self.code,
            "description": self.description,
        }


class LessonPlan(Base):
    __tablename__ = "lesson_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(256))
    subject: Mapped[str] = mapped_column(String(64))
    grade: Mapped[str] = mapped_column(String(32))
    topic: Mapped[str] = mapped_column(Text)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=45)

    gen_provider: Mapped[str] = mapped_column(String(32))
    gen_model: Mapped[str] = mapped_column(String(64))

    standard_ids: Mapped[list] = mapped_column(JSON, default=list)
    content: Mapped[dict] = mapped_column(JSON)  # structured lesson (see schemas.LESSON_SCHEMA)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="lesson_plan",
        cascade="all, delete-orphan",
        order_by="Evaluation.created_at.desc()",
    )

    @property
    def latest_evaluation(self) -> "Evaluation | None":
        return self.evaluations[0] if self.evaluations else None


class Evaluation(Base):
    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_plan_id: Mapped[int] = mapped_column(
        ForeignKey("lesson_plans.id", ondelete="CASCADE"), index=True
    )

    eval_provider: Mapped[str] = mapped_column(String(32))
    eval_model: Mapped[str] = mapped_column(String(64))

    overall_score: Mapped[float] = mapped_column(Float)  # 0–100
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str] = mapped_column(Text, default="")
    dimensions: Mapped[list] = mapped_column(JSON, default=list)  # per-rubric scores

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    lesson_plan: Mapped["LessonPlan"] = relationship(back_populates="evaluations")
