# 🍎 Lessonsmith

**A teacher-focused, LLM-agnostic lesson plan generator with built-in quality review, aligned to US educational standards.**

Lessonsmith lets a teacher describe a lesson, pick the US standards it should hit, and choose *which* LLM generates the plan and *which* LLM reviews it for quality. It's a working demo of the product pattern: **generate → evaluate → align**.

## What it does

1. **Generate** — Turn a subject, grade, topic, duration, and selected standards into a complete, classroom-ready lesson plan (objectives, standards alignment, lesson flow, differentiation, assessment, homework).
2. **Evaluate** — An LLM-as-judge scores every plan against a 6-part rubric (Standards Alignment, Age Appropriateness, Completeness, Clarity, Engagement, Assessment Quality) and gives a 0–100 quality score with actionable suggestions. The reviewer can run on a *different* model than the generator — a deliberate cross-check.
3. **Align** — Search and attach standards from a framework-agnostic catalog (Common Core Math + ELA and NGSS are seeded; the data model scales to all US standards, including state frameworks).

## LLM flexibility

The whole product talks to a single [`LLMProvider`](app/llm/base.py) interface, so any provider is a drop-in substitute:

| Provider | Models (default) | Notes |
| --- | --- | --- |
| `anthropic` | `claude-opus-4-8`, `claude-sonnet-5`, `claude-haiku-4-5` | Official Anthropic SDK, structured outputs |
| `openai` | `gpt-4o`, `gpt-4o-mini`, `gpt-4.1` | Official OpenAI SDK, strict JSON schema |
| `demo` | — | Offline engine; runs with **no API keys** so the app works before credentials are wired |

Model lists are configurable via env vars (`LESSONSMITH_CLAUDE_MODELS`, `LESSONSMITH_OPENAI_MODELS`).

## Architecture

```
FastAPI (server-rendered Jinja UI)
├── app/llm/            provider abstraction (anthropic / openai / demo)
├── app/services/       generator, evaluator (LLM-as-judge), standards search
├── app/schemas.py      shared JSON schemas (structured outputs, both providers)
├── app/models.py       Standard, LessonPlan, Evaluation (SQLAlchemy)
└── data/               standards seed
```

- **DB:** SQLite locally, **Neon Postgres** in production — chosen by `DATABASE_URL`.
- **Host:** **Render** web service (see `render.yaml`).

## Run locally

```bash
cd lessonsmith
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed          # load the standards catalog into SQLite
uvicorn app.main:app --reload
```

Open http://localhost:8000. With no API keys, it runs in **demo** mode. Add keys in a `.env` file (see `.env.example`) to use Claude and/or GPT.

## Deploy: GitHub → Render + Neon

Lessonsmith is built to be **staged, not run locally**. Steps that need your accounts/credentials (I can't enter these for you):

1. **GitHub** — create a repo and push:
   ```bash
   git init && git add . && git commit -m "Lessonsmith: initial commit"
   git branch -M main
   git remote add origin https://github.com/<you>/lessonsmith.git
   git push -u origin main
   ```
2. **Neon** — create a project at [neon.tech](https://neon.tech), copy the Postgres connection string.
3. **Render** — [render.com](https://render.com) → **New + → Blueprint**, select the repo. Render reads `render.yaml`. In the dashboard set:
   - `DATABASE_URL` → your Neon connection string
   - `ANTHROPIC_API_KEY` and/or `OPENAI_API_KEY`
4. Deploy. The build seeds the standards catalog; the app boots and `/healthz` reports provider status.

## Extending

- **All US standards:** run `python -m scripts.seed path/to/full_standards.json` with the same record shape (`framework`, `subject`, `grade`, `code`, `description`). Sources like the Common Standards Project expose the full corpus.
- **New providers:** implement `LLMProvider.complete_json` and register it in `app/llm/registry.py`.
- **Rubric:** edit `EVAL_DIMENSIONS` in `app/schemas.py` and the evaluator system prompt in `app/prompts.py`.
