"""Lessonsmith FastAPI application: routes + server-rendered UI."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db, init_db
from .llm import LLMError
from .models import Evaluation, LessonPlan
from .services import evaluator, generator
from .services import standards as standards_svc

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Lessonsmith", version="0.1.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.on_event("startup")
def _startup() -> None:
    init_db()


def _provider_model_map() -> dict[str, list[str]]:
    return {p: settings.models_for(p) for p in settings.available_providers()}


def _render_index(
    request: Request, db: Session, *, error: str | None = None, status_code: int = 200
) -> HTMLResponse:
    recent = list(
        db.scalars(select(LessonPlan).order_by(LessonPlan.created_at.desc()).limit(10))
    )
    provider_models = _provider_model_map()
    facets = standards_svc.facets(db)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "recent": recent,
            "provider_models": provider_models,
            "provider_models_json": json.dumps(provider_models),
            "providers": list(provider_models.keys()),
            "facets": facets,
            "pass_threshold": settings.pass_threshold,
            "error": error,
        },
        status_code=status_code,
    )


@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    return _render_index(request, db)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "providers": settings.available_providers()}


@app.get("/api/standards")
def api_standards(
    q: str = "",
    framework: str = "",
    grade: str = "",
    subject: str = "",
    db: Session = Depends(get_db),
) -> JSONResponse:
    results = standards_svc.search_standards(
        db, query=q, framework=framework, grade=grade, subject=subject
    )
    return JSONResponse([s.as_dict() for s in results])


@app.post("/lessons")
def create_lesson(
    request: Request,
    subject: str = Form(...),
    grade: str = Form(...),
    topic: str = Form(...),
    duration_minutes: int = Form(45),
    goals: str = Form(""),
    gen_provider: str = Form(...),
    gen_model: str = Form(...),
    eval_provider: str = Form(...),
    eval_model: str = Form(...),
    standard_ids: list[int] = Form(default=[]),
    db: Session = Depends(get_db),
):
    selected = standards_svc.get_standards_by_ids(db, standard_ids)
    standards_payload = [s.as_dict() for s in selected]

    try:
        lesson = generator.generate_lesson(
            provider=gen_provider,
            model=gen_model,
            subject=subject,
            grade=grade,
            topic=topic,
            duration_minutes=duration_minutes,
            goals=goals,
            standards=standards_payload,
        )
    except LLMError as exc:
        return _render_index(
            request, db, error=f"Generation failed: {exc}", status_code=502
        )

    plan = LessonPlan(
        title=lesson.get("title", topic)[:256],
        subject=subject,
        grade=grade,
        topic=topic,
        duration_minutes=duration_minutes,
        gen_provider=gen_provider,
        gen_model=gen_model,
        standard_ids=[s.id for s in selected],
        content=lesson,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    # Quality review with the (possibly different) evaluator model.
    try:
        result = evaluator.evaluate_lesson(
            provider=eval_provider,
            model=eval_model,
            lesson=lesson,
            standards=standards_payload,
        )
        db.add(
            Evaluation(
                lesson_plan_id=plan.id,
                eval_provider=eval_provider,
                eval_model=eval_model,
                overall_score=result["overall_score"],
                passed=result["passed"],
                summary=result.get("summary", ""),
                dimensions=result.get("dimensions", []),
            )
        )
        db.commit()
    except LLMError:
        # Lesson is saved; evaluation can be retried from the detail page.
        pass

    return RedirectResponse(url=f"/lessons/{plan.id}", status_code=303)


@app.get("/lessons/{lesson_id}", response_class=HTMLResponse)
def lesson_detail(
    lesson_id: int, request: Request, db: Session = Depends(get_db)
) -> HTMLResponse:
    plan = db.get(LessonPlan, lesson_id)
    if plan is None:
        return templates.TemplateResponse(
            request, "not_found.html", {}, status_code=404
        )
    aligned = standards_svc.get_standards_by_ids(db, plan.standard_ids or [])
    provider_models = _provider_model_map()
    return templates.TemplateResponse(
        request,
        "lesson.html",
        {
            "plan": plan,
            "lesson": plan.content,
            "evaluation": plan.latest_evaluation,
            "aligned": aligned,
            "provider_models": provider_models,
            "provider_models_json": json.dumps(provider_models),
            "providers": list(provider_models.keys()),
            "pass_threshold": settings.pass_threshold,
        },
    )


@app.post("/lessons/{lesson_id}/evaluate")
def reevaluate(
    lesson_id: int,
    request: Request,
    eval_provider: str = Form(...),
    eval_model: str = Form(...),
    db: Session = Depends(get_db),
):
    plan = db.get(LessonPlan, lesson_id)
    if plan is None:
        return RedirectResponse(url="/", status_code=303)
    aligned = standards_svc.get_standards_by_ids(db, plan.standard_ids or [])
    try:
        result = evaluator.evaluate_lesson(
            provider=eval_provider,
            model=eval_model,
            lesson=plan.content,
            standards=[s.as_dict() for s in aligned],
        )
        db.add(
            Evaluation(
                lesson_plan_id=plan.id,
                eval_provider=eval_provider,
                eval_model=eval_model,
                overall_score=result["overall_score"],
                passed=result["passed"],
                summary=result.get("summary", ""),
                dimensions=result.get("dimensions", []),
            )
        )
        db.commit()
    except LLMError:
        pass
    return RedirectResponse(url=f"/lessons/{plan.id}", status_code=303)
