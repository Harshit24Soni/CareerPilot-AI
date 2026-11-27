# CareerPilot AI

Personal AI-powered job discovery, compatibility evaluation, PPO intelligence, resume studio, and human-approved application intelligence platform.

## Core Principles

- **Zero Fabrication:** All candidate qualifications, resumes, and application answers derive strictly from verified candidate records.
- **Hard Human Approval Gate:** No job application may ever be submitted without explicit human approval (`user_approvals` + DB state-machine constraint).
- **Zero-Cost Local-First Architecture:** Runs fully on local/free-tier infrastructure (Python 3.11, FastAPI, PostgreSQL 18, React 18, deterministic + local AI fallbacks).

## Tech Stack

- **Backend:** Python 3.11.3 (`uv`), FastAPI, SQLAlchemy 2.0, `psycopg[binary]`, Alembic, Pydantic v2, Pytest
- **Database:** PostgreSQL 18 (Docker Compose `postgres:18-alpine` default; local PostgreSQL 18 fallback)
- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Shadcn UI, TanStack Query, Zustand, React Router
- **AI & Documents (Phases 3–4):** Deterministic matching, Ollama, optional Sentence Transformers / Gemini API, `python-docx`, ReportLab, Playwright

## Documentation

- [Master Specification](docs/MASTER_SPEC.md)
- [Orchestrator Instructions](docs/ORCHESTRATOR_INSTRUCTIONS.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Persistent Task Board](docs/TASK_BOARD.md)
- [Decisions Log](docs/DECISIONS.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)
- [Testing Guide](docs/TESTING.md)

## Quickstart

Setup scripts (`scripts/dev.ps1`), Docker Compose (`infra/docker-compose.yml`), backend, and frontend shells are being provisioned in Phase 0 (`P0-01`–`P0-07`). Always run Python commands via `uv run` to avoid Windows Store `python.exe` PATH shadowing.
