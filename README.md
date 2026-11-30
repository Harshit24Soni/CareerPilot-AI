# CareerPilot AI

Personal AI-powered job discovery, compatibility evaluation, PPO intelligence, resume studio, and human-approved application intelligence platform.

## Core Principles

- **Zero Fabrication:** All candidate qualifications, resumes, and application answers derive strictly from verified candidate records (no invented qualifications, metrics, or experiences).
- **Hard Human Approval Gate:** By architecture (`docs/DATABASE_SCHEMA.md` + `docs/API_DESIGN.md`, scheduled for Phase 4), no job application may ever be submitted without explicit human approval (`user_approvals` + DB state-machine constraint).
- **Zero-Cost Local-First Architecture:** Runs on local/free-tier infrastructure (Python 3.11.3, FastAPI, PostgreSQL 18, React 18, deterministic + optional local/free AI fallbacks).

## Current Implementation Status (Phase 0 Complete)

- **Implemented & Verified (Phase 0):**
  - Pinned Docker Compose PostgreSQL 18 (`infra/docker-compose.yml` -> `postgres:18-alpine` on port `5433`, isolated `careerpilot_test` DB; local PG 18 fallback documented).
  - FastAPI modular monolith core (`backend/app/core/` + 12 domain module packages), single-user Bearer/`cp_session` auth, RFC 7807 sanitized errors, `/api/v1/health*`, `/api/v1/auth/*`, `/api/v1/settings`, and Alembic baseline `0001_initial_core_schema` (5 core tables).
  - React `^18.3.1` Calm Tech dashboard shell (`frontend/`), `DOMPurify` + `https?://` sanitizers, all 11 navigation routes + `/profile` + `/calendar` + `*` 404.
  - GitHub Actions CI (`.github/workflows/ci.yml`) verified green on `main`.
- **Planned (Phases 1–6 — Not Yet Implemented):** Candidate profile & resume upload/extraction (Phase 1), ATS discovery & normalization (Phase 2), eligibility/matching/PPO intelligence (Phase 3), resume tailoring & Playwright application preparation + DB approval gate (Phase 4), full dashboard analytics & calendar views (Phase 5), notifications & cloud deployment (Phase 6).

## Tech Stack

- **Backend:** Python 3.11.3 (`uv`), FastAPI, SQLAlchemy 2.0, `psycopg[binary]`, Alembic, Pydantic v2, Pytest
- **Database:** PostgreSQL 18 (Docker Compose `postgres:18-alpine` default; local PostgreSQL 18 fallback)
- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Shadcn UI, TanStack Query, Zustand, React Router, DOMPurify
- **AI & Documents (Phases 1–4):** Deterministic extraction/matching, `pypdf`, `python-docx`, ReportLab, Ollama, optional Sentence Transformers / consent-gated Gemini API, Playwright

## Documentation

- [Master Specification](docs/MASTER_SPEC.md)
- [Orchestrator Instructions](docs/ORCHESTRATOR_INSTRUCTIONS.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Database Schema Blueprint (42 Tables)](docs/DATABASE_SCHEMA.md)
- [API Design Contract](docs/API_DESIGN.md)
- [OpenAPI Documentation (Phase 0)](docs/API_DOCUMENTATION.md)
- [Deployment & Infrastructure Guide](docs/DEPLOYMENT.md)
- [Security & Privacy Baseline](docs/SECURITY.md)
- [Persistent Task Board](docs/TASK_BOARD.md)
- [Decisions Log](docs/DECISIONS.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)
- [Testing Guide](docs/TESTING.md) & [Test Report](docs/TEST_REPORT.md)

## Quickstart (Phase 0 Local Runtime)

1. Copy `.env.example` to `.env` at the repository root.
2. Start Docker Desktop, then run:
   ```powershell
   .\scripts\dev.ps1 -Task db-up
   .\scripts\dev.ps1 -Task migrate
   .\scripts\dev.ps1 -Task backend   # Starts FastAPI on 127.0.0.1:8000 (--loop asyncio:SelectorEventLoop)
   .\scripts\dev.ps1 -Task frontend  # Starts Vite dev server on localhost:5173
   ```
3. Run tests via `.\scripts\dev.ps1 -Task test-backend` and `.\scripts\dev.ps1 -Task test-frontend`. Always run Python commands via `uv run` or `.\scripts\dev.ps1` to avoid Windows Store `python.exe` PATH shadowing.
