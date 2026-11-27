# CAREERPILOT AI — PERSISTENT TASK BOARD

**Current Phase:** Pre-Phase 0 (Awaiting Product Owner Approval)  
**Coordinator:** Lead Orchestrator (CTO)  
**Status Legend:** `PLANNED` | `READY` | `IN_PROGRESS` | `BLOCKED` | `IN_REVIEW` | `TESTING` | `FAILED` | `COMPLETED`

---

## 1. Milestone Roadmap (Phases 0 – 6)

| Phase | Milestone Name | Scope Summary | Gate Status |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Foundation, Repo, DB & Config | Git init, tooling (`uv`/Python 3.11 + Node 22), backend/frontend skeletons, Docker Postgres, full baseline SQLAlchemy 2.0 + Alembic schema, CI, health check, core docs | `PLANNED` (Awaiting Approval) |
| **Phase 1** | Candidate Profile & Resume Ingestion | Candidate CRUD + verification workflow, PDF/DOCX parser, immutable master resume store, Profile UI | `PLANNED` |
| **Phase 2** | Discovery Engine & Company Registry | 100–150 company YAML registry, `BaseSourceAdapter`, Greenhouse/Lever/Ashby/career-page/alert adapters, dedup/expiration, APScheduler + GHA | `PLANNED` |
| **Phase 3** | Eligibility, AI Matching & PPO Intel | Deterministic eligibility rules, 7-weight scoring, Ollama/Sentence-Transformers/Gemini/deterministic fallback, PPO evidence classifier | `PLANNED` |
| **Phase 4** | Resume Studio & Application Prep | ATS gap analysis, factual DOCX/PDF generator, Strategy Engine, Playwright form preparer, **Human Approval State Machine** | `PLANNED` |
| **Phase 5** | Frontend Dashboard & Analytics | Calm Tech 11-page React dashboard, Overview KPIs, Job comparison, Jan–Apr 2027 Opportunity Calendar, Tracker & DB Analytics | `PLANNED` |
| **Phase 6** | Notifications, Hardening & Deployment | Dashboard + opt-in email alerts, security audit, Playwright E2E regression, Supabase/Vercel/Local deployment verification | `PLANNED` |

---

## 2. Phase 0 Detailed Task Breakdown

> **Rule:** Every task follows `STEP A`–`STEP K` (`ORCHESTRATOR_INSTRUCTIONS.md` §5). Parallel execution is permitted **only** when dependencies are satisfied and file scopes are strictly disjoint.

### Task `P0-01`: Git Initialization, Ignore Rules & Root Tooling Conventions
- **Objective:** Establish clean version control, ignore rules, and project README baseline.
- **Description:** Initialize Git repository (`main` branch), populate `.gitignore` (Python `.venv`, `__pycache__`, `.env*`, `node_modules`, `dist`, Playwright artifacts, local candidate resumes/uploads, DB dumps), populate `README.md` with quickstart/architecture overview, and create `docs/DECISIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`, `docs/DEFECT_LOG.md`, `docs/TEST_REPORT.md`, `docs/DEPLOYMENT_STATUS.md`.
- **Dependencies:** Human approval of Phase 0 plan.
- **Responsible Agent:** `coordinator` + `devops-engineer`
- **Files Allowed to Change:** `.gitignore`, `README.md`, `docs/DECISIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`, `docs/DEFECT_LOG.md`, `docs/TEST_REPORT.md`, `docs/DEPLOYMENT_STATUS.md`
- **Expected Output:** Clean `git status` on `main` with initial baseline commit; initialized governance docs.
- **Acceptance Criteria:** `git branch` shows `main`; `.env` and binary upload folders are ignored; no secrets tracked.
- **Tests Required:** `git status`, `git check-ignore` verification on sample `.env`, `.venv`, and `node_modules` paths.
- **Status:** `PLANNED`

### Task `P0-02`: Architecture Contract Lock (Schema & API Specification)
- **Objective:** Finalize canonical database schema and REST API contract docs before code generation.
- **Description:** Consult `backend-engineer`, `discovery-engineer`, `ai-engineer`, `frontend-engineer`, and `qa-engineer`; author `docs/DATABASE_SCHEMA.md` (exact columns, types, FKs, unique indexes for all §20 tables) and `docs/API_DESIGN.md` (request/response DTOs, error envelope, approval gate endpoints). Log key ADRs in `docs/DECISIONS.md`.
- **Dependencies:** `P0-01`
- **Responsible Agent:** `software-architect`
- **Files Allowed to Change:** `docs/DATABASE_SCHEMA.md`, `docs/API_DESIGN.md`, `docs/DECISIONS.md`
- **Expected Output:** Signed-off ERD & API contract specifications ready for implementation.
- **Acceptance Criteria:** All 38+ tables from `MASTER_SPEC.md` §20 represented with constraints; all 13 backend modules mapped; all consulted specialists sign off with zero unresolved interface conflicts.
- **Tests Required:** Orchestrator & peer review checklist verification against `MASTER_SPEC.md` §12–§25.
- **Status:** `PLANNED`

### Task `P0-03`: Local Infrastructure, Environment Config & Docker PostgreSQL
- **Objective:** Provision reproducible zero-cost local database and environment configuration templates.
- **Description:** Create `infra/docker-compose.yml` (PostgreSQL 16/18 alpine with persistent volume and healthcheck), `.env.example` (documented local/Supabase/Ollama/optional Gemini vars with safe defaults), and `Makefile` / PowerShell dev scripts (`scripts/dev.ps1`) pinned to `uv` + Python 3.11.3.
- **Dependencies:** `P0-01`
- **Responsible Agent:** `devops-engineer`
- **Files Allowed to Change:** `infra/docker-compose.yml`, `.env.example`, `scripts/*`, `docs/DEPLOYMENT.md`
- **Expected Output:** Working local PostgreSQL container config and validated `.env.example`.
- **Acceptance Criteria:** `docker compose config` validates cleanly; Postgres starts and accepts connections (or fallback instructions documented if Docker daemon is stopped); zero hardcoded secrets.
- **Tests Required:** `docker compose config` validation + `psql` / connection smoke test.
- **Status:** `PLANNED`

### Task `P0-04`: Backend Modular Monolith Skeleton & Core Layer
- **Objective:** Bootstrap Python 3.11 (`uv`) FastAPI project with strict configuration, logging, DB session/transactions, error sanitization, and module stubs.
- **Description:** Create `backend/pyproject.toml`, `backend/app/main.py`, `backend/app/core/` (`config.py`, `database.py`, `logging.py`, `exceptions.py`, `security.py`, `pagination.py`), and empty package scaffolds for all 13 modules (`core`, `candidate`, `companies`, `sources`, `discovery`, `jobs`, `matching`, `eligibility`, `resume`, `applications`, `notifications`, `analytics`, `audit`). Implement `/api/v1/health` and `/api/v1/health/ready` (checking DB connectivity).
- **Dependencies:** `P0-02`, `P0-03`
- **Responsible Agent:** `backend-engineer`
- **Files Allowed to Change:** `backend/pyproject.toml`, `backend/uv.lock`, `backend/app/**/*`
- **Expected Output:** Installable Python 3.11 backend venv and runnable FastAPI server with `/api/v1/health` and `/api/v1/health/ready`.
- **Acceptance Criteria:** `ruff check`, `mypy` (or pyright), and FastAPI app startup succeed; `/api/v1/health` returns `200 OK`; sanitized JSON error handler masks internal tracebacks in non-debug mode.
- **Tests Required:** Unit tests for config validation & exception formatting; integration test for `/api/v1/health` and `/api/v1/health/ready`.
- **Status:** `PLANNED`

### Task `P0-05`: SQLAlchemy 2.0 Models & Baseline Alembic Migration
- **Objective:** Implement complete normalized PostgreSQL schema in SQLAlchemy 2.0 and verify forward/rollback migrations.
- **Description:** Implement SQLAlchemy 2.0 typed models matching `docs/DATABASE_SCHEMA.md` across modules; configure `backend/alembic/env.py` and generate baseline migration `0001_initial_schema.py` covering Candidate, Companies/Sources, Jobs/Matches, Resumes, Applications/Approvals, and Automation/Audit tables with all unique constraints, FKs, indexes, and UTC timestamps.
- **Dependencies:** `P0-02`, `P0-04`
- **Responsible Agent:** `backend-engineer` (consulting `software-architect`, `discovery-engineer`, `ai-engineer`)
- **Files Allowed to Change:** `backend/alembic.ini`, `backend/alembic/**/*`, `backend/app/modules/*/models.py`, `backend/app/core/models_base.py`
- **Expected Output:** Idempotent Alembic baseline migration supporting `upgrade head` and `downgrade base`.
- **Acceptance Criteria:** `alembic upgrade head`, `alembic downgrade base`, and `alembic upgrade head` succeed cleanly against PostgreSQL; unique constraints on `(source_id, external_job_id)` and `(candidate_id, job_id)` enforced at DB level.
- **Tests Required:** Pytest DB model & migration round-trip tests + constraint violation tests (duplicate job / duplicate application rejected by DB).
- **Status:** `PLANNED`

### Task `P0-06`: Frontend Calm Tech Skeleton (React 18 + Vite + TS + Tailwind + Shadcn)
- **Objective:** Bootstrap typed React 18 dashboard shell with all 11 navigation routes and API health indicator.
- **Description:** Scaffold `frontend/` with Vite, React 18, TypeScript (strict), Tailwind CSS, Shadcn UI primitives, Lucide icons, TanStack Query, Zustand, and React Router. Build the Calm Tech app shell (left sidebar with all 11 routes from `MASTER_SPEC.md` §21, top bar showing live backend `/api/v1/health/ready` status, loading/error/empty state primitives).
- **Dependencies:** `P0-02` (runs in parallel with `P0-04`/`P0-05`!)
- **Responsible Agent:** `frontend-engineer`
- **Files Allowed to Change:** `frontend/**/*`
- **Expected Output:** Buildable, linted Vite React TypeScript app connecting to `/api/v1/health/ready`.
- **Acceptance Criteria:** `npm run build` (`tsc --noEmit` + `vite build`) and `npm run lint` pass with zero errors; all 11 routes render cleanly without console errors.
- **Tests Required:** Component unit tests (Vitest) + Playwright smoke test verifying sidebar navigation & health badge rendering.
- **Status:** `PLANNED`

### Task `P0-07`: CI Pipeline & Phase 0 Quality Gate Verification
- **Objective:** Automate testing/linting via GitHub Actions and execute independent Phase 0 QA & Security gates.
- **Description:** Create `.github/workflows/ci.yml` running backend lint/typecheck/pytest (with Postgres service container) and frontend typecheck/build/lint (`devops-engineer`). Run full independent verification (`qa-engineer`) and security baseline audit (`security-reviewer`: secret scan, dependency audit, `.gitignore` & CORS/error-sanitization check). Update `TEST_REPORT.md`, `SECURITY.md`, `TESTING.md`, and `IMPLEMENTATION_STATUS.md`.
- **Dependencies:** `P0-03`, `P0-04`, `P0-05`, `P0-06`
- **Responsible Agent:** `devops-engineer`, `qa-engineer`, `security-reviewer`
- **Files Allowed to Change:** `.github/workflows/ci.yml`, `backend/tests/**/*`, `frontend/tests/**/*`, `docs/TEST_REPORT.md`, `docs/SECURITY.md`, `docs/TESTING.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`
- **Expected Output:** Passing local CI checks + signed-off Phase 0 QA & Security reports.
- **Acceptance Criteria:** Zero critical/high defects; all Pytest DB/migration/API tests pass; frontend builds cleanly; security checklist verified.
- **Tests Required:** Full `pytest` suite, Alembic round-trip, `npm run build`, Playwright smoke check, `pip-audit` / `npm audit` / ruff security rules.
- **Status:** `PLANNED`

---

## 3. Parallelism & Dependency Graph for Phase 0

```text
P0-01 (Git + Governance Docs)
  ├──► P0-02 (Architect: DB & API Contracts)
  │      ├──► P0-04 (Backend Skeleton) ──► P0-05 (Models & Alembic) ──┐
  │      └──► P0-06 (Frontend Skeleton) ───────────────────────────────┼──► P0-07 (CI + QA + Security Gate)
  └──► P0-03 (DevOps: Docker Postgres + .env) ─────────────────────────┘
```

- **Parallel Window 1:** `P0-02` (Architect) and `P0-03` (DevOps) after `P0-01`.
- **Parallel Window 2:** `P0-04`/`P0-05` (Backend) and `P0-06` (Frontend) after `P0-02` locks contracts.
- **Integration Checkpoint:** `P0-07` (`devops-engineer` + `qa-engineer` + `security-reviewer` + Coordinator inspection).
