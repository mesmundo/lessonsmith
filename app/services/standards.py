"""Standards lookup helpers."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Standard


def search_standards(
    db: Session,
    *,
    query: str = "",
    framework: str = "",
    grade: str = "",
    subject: str = "",
    limit: int = 50,
) -> list[Standard]:
    stmt = select(Standard)
    if query:
        like = f"%{query.lower()}%"
        from sqlalchemy import func, or_

        stmt = stmt.where(
            or_(
                func.lower(Standard.code).like(like),
                func.lower(Standard.description).like(like),
            )
        )
    if framework:
        stmt = stmt.where(Standard.framework == framework)
    if grade:
        stmt = stmt.where(Standard.grade == grade)
    if subject:
        stmt = stmt.where(Standard.subject == subject)
    stmt = stmt.order_by(Standard.code).limit(limit)
    return list(db.scalars(stmt))


def get_standards_by_ids(db: Session, ids: list[int]) -> list[Standard]:
    if not ids:
        return []
    stmt = select(Standard).where(Standard.id.in_(ids)).order_by(Standard.code)
    return list(db.scalars(stmt))


def facets(db: Session) -> dict:
    """Distinct values for the search filters."""
    frameworks = sorted({f for (f,) in db.execute(select(Standard.framework).distinct())})
    subjects = sorted({s for (s,) in db.execute(select(Standard.subject).distinct())})
    grades = [g for (g,) in db.execute(select(Standard.grade).distinct())]
    grades = _sort_grades(grades)
    return {"frameworks": frameworks, "subjects": subjects, "grades": grades}


_GRADE_ORDER = {"K": 0}


def _sort_grades(grades: list[str]) -> list[str]:
    def key(g: str):
        if g in _GRADE_ORDER:
            return (_GRADE_ORDER[g], g)
        head = g.split("-")[0]
        try:
            return (int(head), g)
        except ValueError:
            return (999, g)

    return sorted(set(grades), key=key)
