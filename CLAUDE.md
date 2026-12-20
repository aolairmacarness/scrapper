# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

AI job assistant: a user uploads a PDF resume, an LLM (Groq or xAI, via an OpenAI-compatible API) extracts structured profile data, jobs are scraped from RemoteOK with Playwright, and the LLM scores each job against the resume. Two independent apps:

- `server/` — FastAPI + SQLAlchemy 2.0 (typed `Mapped[...]` models) + PostgreSQL + Alembic
- `client/` — React 19 + Vite + Tailwind v4 (via `@tailwindcss/vite`), axios

There is no test suite in either app. `server/test_main.http` is a stale PyCharm HTTP scratch file.

## Commands

### Server (run from `server/` — paths like `uploads/` and `.env` are relative to CWD)

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate   # use Python 3.12/3.13; pinned wheels lack 3.15 support
uv pip install -r requirements.txt
playwright install chromium          # required by the job scraper
uvicorn main:app --reload            # http://localhost:8000, docs at /docs
alembic upgrade head                 # apply migrations
alembic revision --autogenerate -m "msg"
```

`psycopg[binary]` is required: `sqlalchemy` is unpinned, and 2.1+ maps `postgresql://` to the psycopg 3 driver.

Required `server/.env` (read by `app/core/config.py` via pydantic-settings; app fails to import without `DATABASE_URL` and `GROQ_API_KEY`):

```
DATABASE_URL=postgresql://postgres:12345678@localhost:5432/job_agent_ai
GROQ_API_KEY=gsk_...        # or an xai-... key; see "LLM integration"
# optional: LLM_BASE_URL, LLM_MODEL, LLM_REASONING_EFFORT, LLM_MAX_COMPLETION_TOKENS
```

Settings are cached at import time, and `--reload` only watches `.py` files, so restart uvicorn after editing `.env`.

Alembic uses the app's `DATABASE_URL` (`alembic/env.py` overrides the stale `sqlalchemy.url` in `alembic.ini`). New models must be imported in `app/models/__init__.py` for autogenerate to see them.

### Client (run from `client/`)

```bash
npm install
npm run dev      # http://localhost:5173
npm run build
npm run lint     # eslint
```

The client's API base URL comes from `VITE_API_URL` at build time (default `http://localhost:8000`, `client/src/services/api.js`). The server's CORS allowlist comes from `CORS_ORIGINS`, comma-separated (default `http://localhost:5173`). Keep the two in step.

### Deployment (Render)

`render.yaml` is a Render Blueprint: Postgres, the backend as a **Docker** service (`server/Dockerfile`, based on `mcr.microsoft.com/playwright/python`, since Playwright needs Chromium's system libraries), and the client as a static site. The image tag must match the `playwright==` pin in `requirements.txt`. The container runs `alembic upgrade head` on start. Test locally with `docker build -t scrapper-api server/`.

## Architecture

### Pipeline (four sequential POST endpoints, all keyed by `resume_id`)

The client (`client/src/components/JobAgentDashboard.jsx`, the only real UI component) drives these in order; each step depends on DB rows written by the previous one:

1. `POST /resume/upload` — saves PDF to `server/uploads/<uuid>.pdf`, extracts text with PyMuPDF (`fitz`), inserts `resumes` row.
2. `POST /analysis/{resume_id}` — sends extracted text to the LLM with `RESUME_PROMPT`, stores parsed JSON in `resume_analysis` (individual columns plus the full `raw_response`).
3. `POST /job/search/{resume_id}` — takes `preferred_roles[0]` from the analysis (fallback "Software Developer"), scrapes up to 20 jobs from `remoteok.com/remote-<role>-jobs` with sync Playwright, upserts into `jobs` (deduped by unique `url`).
4. `POST /recommendation/{resume_id}` — for **every** row in `jobs` (not only the ones from step 3), makes one LLM call with `RECOMMENDATION_PROMPT` and inserts a `recommendations` row. Re-running it creates duplicate recommendations. The scraper never fills `description`, so the LLM matches on title/company only and scores are mostly low.

Steps 1–3 run automatically after upload; step 4 runs on a button click.

### Server layering

`main.py` → `app/routers/__init__.py` (`api_router` mounts all routers with prefixes) → `app/routers/*` (thin) → `app/services/*` (static/class-method classes holding the logic, take a `Session`) → `app/models/*`. DB sessions come from the `get_db` dependency in `app/database/db.py`. Pydantic response schemas are all in `app/schemas/resume.py`.

### LLM integration

- All LLM calls go through `GroqService.generate_json` (`app/services/groq_service.py`), despite the name a plain `httpx` client for any OpenAI-compatible `/chat/completions` API (the `groq` SDK is no longer used), temperature 0. It strips markdown fences and falls back to regex-extracting the first `{...}` block before raising.
- Provider is chosen in `Settings.model_post_init` (`app/core/config.py`) from the `GROQ_API_KEY` prefix: `gsk_` → Groq (`https://api.groq.com/openai/v1`, `openai/gpt-oss-20b`), `xai-` → xAI (`https://api.x.ai/v1`, `grok-4.20-0309-non-reasoning`). `LLM_BASE_URL` / `LLM_MODEL` in `.env` override these. Groq retires models over time (`llama-3.1-8b-instant` is gone); list current ones with `GET {LLM_BASE_URL}/models`.
- Reasoning models (Groq `openai/gpt-oss-*`, `qwen/qwen3*`) can exhaust the token budget reasoning and return empty content (`finish_reason="length"`). `REASONING_DEFAULTS` in `config.py`, keyed by (base URL, model prefix), adds `reasoning_effort` / `max_completion_tokens` only for matching Groq models, since other providers may reject those fields; `LLM_REASONING_EFFORT` / `LLM_MAX_COMPLETION_TOKENS` override.
- Requests are retried on 429/5xx (honoring `Retry-After`) and connect errors only, not read timeouts. Every failure raises `LLMError`, which `main.py` maps to HTTP 502 with the provider's message. `RecommendationService` skips and logs per-job failures and still commits the rest; it raises only if every job failed.
- Routes that call the LLM or Playwright must be plain `def`, not `async def`: the calls are blocking and would stall the event loop.
- Prompts live in `app/prompts/` as `str.format` templates — literal JSON braces in them must be doubled (`{{ }}`).
- Callers index the LLM result directly (e.g. `result["match_score"]`), so changing a prompt's JSON shape requires updating the consuming service and the model/schema.
