# CAREERPILOT AI — PERSISTENT TASK BOARD

**Current Phase:** Phase 0 — Foundation, Repo, DB & Config (`P0-01`, `P0-02`, `P0-04`, `P0-06` Completed; `P0-03` Live PG18 Ping Pending; `P0-05` In Progress)  
**Coordinator:** Lead Orchestrator (CTO)  
**Active Specialists (Pre-Phase 0 / Phase 0):** `software-architect`, `devops-engineer`, `backend-engineer`, `frontend-engineer`, `qa-engineer`, `security-reviewer` *(keep `discovery-engineer` and `ai-engineer` inactive until Phases 2–3)*  
**Status Legend:** `PLANNED` | `READY` | `IN_PROGRESS` | `BLOCKED` | `IN_REVIEW` | `TESTING` | `FAILED` | `COMPLETED`

---

## 1. Milestone Roadmap (Phases 0 – 6)

| Phase | Milestone Name | Scope Summary | Gate Status |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Foundation, Repo, DB & Config | Git init + baseline commit (`main`), `uv`/Python 3.11.3 + Node 22/React 18 skeletons, Docker `postgres:18-alpine` (local PG 18 fallback), core Alembic `0001` migration (5 core tables), CI, health checks, core docs | `IN_PROGRESS` |
| **Phase 1** | Candidate Profile & Resume Ingestion | Alembic `0002` (8 candidate + 6 resume tables), Candidate CRUD + verification workflow, PDF/DOCX parser, immutable master resume store, Profile UI | `PLANNED` |
| **Phase 2** | Discovery Engine & Company Registry | Alembic `0003` (companies/sources/jobs tables), 100–150 company YAML registry, `BaseSourceAdapter`, Greenhouse/Lever/Ashby/career-page/alert adapters, normalization, dedup/expiration, APScheduler + GHA, `SOURCE_INTEGRATION_GUIDE.md` | `PLANNED` |
| **Phase 3** | Eligibility, AI Matching & PPO Intel | Alembic `0004` (`job_matches`, `ai_analysis_runs`), deterministic eligibility rules, 7-weight scoring, Ollama/ST/Gemini/deterministic fallback, PPO classifier, `AI_MATCHING_DESIGN.md` | `PLANNED` |
| **Phase 4** | Resume Studio & Application Prep | Alembic `0005` (applications/approvals/contacts/follow-ups), ATS gap analysis, factual DOCX/PDF generator, Strategy Engine, Playwright form preparer, **Human Approval State Machine**, Playwright E2E harness, `APPLICATION_AUTOMATION.md` | `PLANNED` |
| **Phase 5** | Frontend Dashboard & Analytics | Calm Tech 11-page React dashboard + DOMPurify XSS guard, Overview KPIs, Job comparison, Jan–Apr 2027 Opportunity Calendar, Tracker & DB Analytics | `PLANNED` |
| **Phase 6** | Notifications, Hardening & Deployment | Dashboard + opt-in email alerts, security audit, Playwright E2E regression, Supabase/Vercel/Local deployment verification & final report | `PLANNED` |

---

## 2. Phase 0 Detailed Task Breakdown

> **Governance Rules:**
> 1. Every task follows `STEP A`–`STEP K` (`ORCHESTRATOR_INSTRUCTIONS.md` §5).
> 2. Writers (`P0-02`–`P0-06`) run in isolated `Workspace="branch"` / `"share"` worktrees after `P0-01` commits the `main` baseline.
> 3. Every code/infra task (`P0-03`–`P0-06`) requires `qa-engineer` `STEP G` verification on its candidate branch before merging to `main` (`STEP K`).
> 4. `DEFECT_LOG.md` tracks `Task ID`, `Branch`, `Round (1/3..3/3)`, and `Escalation Triggered` with a max 3-round cap.

### Task `P0-01`: Git Initialization, Ignore Rules & Governance Baseline
- **Objective:** Inspect Git state, preserve existing files, initialize `main` with a baseline commit, and seed persistent project governance files before any branching.
- **Description:** Verify no existing `.git` repo; preserve `docs/MASTER_SPEC.md`, `docs/ORCHESTRATOR_INSTRUCTIONS.md`, `docs/ARCHITECTURE.md`, and `docs/TASK_BOARD.md`; run `git init -b main`; populate `.gitignore` (`.venv`, `__pycache__`, `.env*`, `node_modules`, `dist`, `playwright-report/`, `test-results/`, local resume/upload dirs, `*.sql`, `*.dump`); add `.python-version` (`3.11.3`); populate `README.md`; initialize `docs/DECISIONS.md` (incl. ADR-001 Phase 2 normalization placement), `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`, `docs/TESTING.md`, `docs/DEFECT_LOG.md` (with 9 §6 fields + `Task ID`/`Branch`/`Round 1/3..3/3`), `docs/TEST_REPORT.md` (commit, branch, exact command, pass/fail/skip, coverage %, raw summary), and `docs/DEPLOYMENT_STATUS.md`; create initial baseline commit on `main`.
- **Dependencies:** Explicit Human Product Owner authorization of Phase 0.
- **Responsible Agent:** `coordinator` (executed directly before spawning parallel branch subagents)
- **Files Allowed to Change:** `.gitignore`, `.python-version`, `README.md`, `docs/DECISIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`, `docs/TESTING.md`, `docs/DEFECT_LOG.md`, `docs/TEST_REPORT.md`, `docs/DEPLOYMENT_STATUS.md`
- **Expected Output:** Initialized Git repo on `main` with baseline commit and complete governance templates.
- **Acceptance Criteria:** `git log -1` shows baseline commit on `main`; all existing spec/architecture files intact; secrets, env files, caches, uploads, and dumps are ignored.
- **Tests Required:** `git status`, `git log -1`, and `git check-ignore -v` on `.env`, `.env.local`, `.venv/`, `backend/__pycache__/`, `frontend/node_modules/`, `frontend/playwright-report/`, `uploads/resume.pdf`, `backup.sql`.
- **Status:** `COMPLETED`

### Task `P0-02`: Architecture Contract Lock (42-Table Blueprint & `/api/v1` Contracts)
- **Objective:** Lock the canonical 42-table database blueprint and `/api/v1` REST contracts before parallel backend/frontend coding.
- **Description:** Consult `backend-engineer`, `frontend-engineer`, and `qa-engineer` (with `security-reviewer` input on auth/approval); author `docs/DATABASE_SCHEMA.md` (all **42 tables** from `MASTER_SPEC.md` §20 with exact columns/constraints locked for Phases 0–1 and FK/dedup/approval-gate contracts locked for Phases 2–4: `company_sources` vs `job_sources`, `jobs` partial unique indexes, `applications.current_approval_id` FK + `CHECK` constraint, `candidate_achievements`, `candidate_preferences` 1:1, `job_matches` unique + `is_saved`, `resumes` partial unique `is_master`, soft-delete vs `ON DELETE RESTRICT` vs append-only rules) and `docs/API_DESIGN.md` (`PaginatedResponse<T>`, single RFC 7807 error envelope, single-user auth contract, `/api/v1` endpoints including `/auth`, `/eligibility`, `/calendar/opportunities`, `/jobs/{id}/ppo`, `/jobs/{id}/history`, `/applications/*`, `/resumes/documents`, `/analytics/resumes`, `/audit/ai-runs`, `/settings`). Update `docs/DECISIONS.md` with contract ADRs.
- **Dependencies:** `P0-01`
- **Responsible Agent:** `software-architect` (consults `backend-engineer`, `frontend-engineer`, `qa-engineer`, `security-reviewer`)
- **Files Allowed to Change:** `docs/DATABASE_SCHEMA.md`, `docs/API_DESIGN.md`, `docs/DECISIONS.md`
- **Expected Output:** Signed-off 42-table ERD and `/api/v1` DTO/endpoint contract specifications.
- **Acceptance Criteria:** All 42 tables in `MASTER_SPEC.md` §20 accounted for 1:1; approval DB constraint & auth guard defined; zero unresolved interface conflicts across consulted specialists.
- **Tests Required:** Orchestrator & specialist sign-off review checklist verifying 42-table mapping, state machine transition table, and API pagination/error envelopes.
- **Status:** `COMPLETED`

### Task `P0-03`: Local PostgreSQL 18 Infrastructure, `.env.example` & Dev Scripts
- **Objective:** Provision pinned Docker Compose PostgreSQL 18 (`postgres:18-alpine`) as default local DB, document local PostgreSQL 18 fallback, and create PowerShell `uv` dev helpers.
- **Description:** Create `infra/docker-compose.yml` pinned to `postgres:18-alpine` with volume mounted at `/var/lib/postgresql` (PostgreSQL 18 layout), `${POSTGRES_PORT:-5433}:5432` host port mapping (avoiding collision with local Windows PG 18 on `5432`), `pg_isready` healthcheck, and `careerpilot` + `careerpilot_test` init support; create `.env.example` (Docker PG 18 default, local PG 18 fallback, `TEST_DATABASE_URL` pointing to `careerpilot_test`, Supavisor IPv4 pooler docs, optional Gemini disabled by default, `DEBUG=false`, `ALLOWED_ORIGINS`, single-user auth token config); create `scripts/dev.ps1` using `uv run` (preventing `WindowsApps\python.exe` shadowing); author `docs/DEPLOYMENT.md` covering Docker PG 18, local PG 18 fallback, Supabase Free IPv4/SSL caveats, and Vercel Hobby ↔ local FastAPI limitations.
- **Dependencies:** `P0-01` (runs in parallel with `P0-02` in isolated branch/worktree)
- **Responsible Agent:** `devops-engineer` (verified by `qa-engineer`)
- **Files Allowed to Change:** `infra/docker-compose.yml`, `infra/postgres/init.sql`, `.env.example`, `scripts/dev.ps1`, `docs/DEPLOYMENT.md`
- **Expected Output:** Validated `postgres:18-alpine` Compose stack, `.env.example`, PowerShell dev script, and `DEPLOYMENT.md`.
- **Acceptance Criteria:** `docker compose config` passes; Postgres 18 starts cleanly (or local PG 18 fallback verified if Docker daemon unavailable) and `SELECT version();` confirms `PostgreSQL 18.x`; `careerpilot_test` DB is isolated from dev DB; zero hardcoded secrets.
- **Tests Required:** `docker compose config`, live DB connection + `SELECT version();` check for PG 18.x, and `qa-engineer` `STEP G` verification before merge to `main`.
- **Status:** `TESTING` *(files verified & merged; live Docker PG 18 `SELECT version()` pending Docker Desktop start)*

### Task `P0-04`: Backend Modular Monolith Core & Security/Health Baseline
- **Objective:** Bootstrap Python 3.11.3 (`uv`) FastAPI project with strict config, `psycopg[binary]` DB layer, RFC 7807 error handling, single-user auth guard, and clean 13-module layout.
- **Description:** Create `backend/pyproject.toml` (Python `>=3.11,<3.12`, FastAPI, SQLAlchemy 2.0, `psycopg[binary]`, Alembic, Pydantic v2, `pytest`, `pytest-cov`, `ruff`, `mypy`, plus optional `[ai]`/`[docs]` extras); implement `backend/app/main.py` and `backend/app/core/` (`config.py` with `DATABASE_URL` SSL normalization, `database.py`, `models_base.py`, `logging.py`, `exceptions.py` with RFC 7807 + `DEBUG=false` masking, `security.py` with single-user auth & CORS/PNA support, `pagination.py` with `PaginatedResponse<T>`). Create clean package markers (`__init__.py`) for the 12 modules under `backend/app/modules/` (`core` lives at `backend/app/core/`). Implement `/api/v1/health`, `/api/v1/health/ready` (`200` when Postgres 18 reachable, `503` when unreachable), and `/api/v1/auth/*` baseline. Co-author unit/integration tests under `backend/tests/`.
- **Dependencies:** `P0-02`, `P0-03` (runs in parallel with `P0-06` in isolated branch/worktree)
- **Responsible Agent:** `backend-engineer` (verified by `qa-engineer`, audited by `security-reviewer`)
- **Files Allowed to Change:** `backend/pyproject.toml`, `backend/uv.lock`, `backend/app/**/*`, `backend/tests/**/*`
- **Expected Output:** Reproducible `uv` Python 3.11.3 environment, running FastAPI core, and passing unit/API health & security tests.
- **Acceptance Criteria:** `uv run python --version` is `3.11.3`; `uv run ruff check` (incl. `S` security rules), `uv run mypy app`, and `uv run pytest --cov=app` pass; `/api/v1/health/ready` returns `200` on healthy DB and `503` when DB fails; `DEBUG=false` hides stack traces; single-user auth rejects unauthorized protected requests (`401`).
- **Tests Required:** Config & URL normalization unit tests, pagination/RFC 7807 tests, CORS & auth `401`/`200` tests, `/api/v1/health/ready` (`200` & `503`) integration tests, plus `qa-engineer` `STEP G` verification.
- **Status:** `COMPLETED`

### Task `P0-05`: Core SQLAlchemy 2.0 Models & Baseline Alembic Migration (`0001`)
- **Objective:** Implement Phase 0 core models and verify forward/rollback/drift-free Alembic migrations against PostgreSQL 18 (`careerpilot_test`).
- **Description:** Configure `backend/alembic.ini` and `backend/alembic/env.py` (sync `psycopg` driver reading normalized `DATABASE_URL`). Implement the 5 Phase 0 core/audit/settings tables (`system_settings`, `audit_logs`, `automation_runs` with `RUNNING` partial unique lock index, `automation_errors`, `notifications`) using shared `UUID`/`TIMESTAMPTZ` mixins, and generate `0001_initial_core_schema.py` (leaving domain tables to per-phase migrations `0002`–`0005` per `ARCHITECTURE.md` §8). Enforce `TEST_DATABASE_URL` (`*_test`) safety guard in `backend/tests/conftest.py`.
- **Dependencies:** `P0-02`, `P0-04` (runs sequentially on backend branch or chained after `P0-04` merge; parallel with `P0-06`)
- **Responsible Agent:** `backend-engineer` (sole Alembic migration author; verified by `qa-engineer`)
- **Files Allowed to Change:** `backend/alembic.ini`, `backend/alembic/**/*`, `backend/app/core/models_base.py`, `backend/app/modules/{audit,notifications}/models.py`, `backend/app/core/settings_model.py`, `backend/tests/**/*`
- **Expected Output:** Idempotent `0001_initial_core_schema.py` migration verified against PostgreSQL 18 `careerpilot_test`.
- **Acceptance Criteria:** `alembic upgrade head`, `alembic downgrade base`, `alembic upgrade head`, and `alembic check` (zero metadata drift) succeed against `careerpilot_test`; `automation_runs` unique partial lock and FK/UTC defaults enforced at DB level; `conftest.py` blocks migrations against non-`*_test` DBs.
- **Tests Required:** Pytest Alembic round-trip (`upgrade` → `downgrade` → `upgrade`), `alembic check`, DB constraint/rollback/transaction tests, and `qa-engineer` `STEP G` verification.
- **Status:** `IN_PROGRESS`

### Task `P0-06`: Frontend Calm Tech Shell (Pinned React 18 + Vite + TS + Tailwind + Shadcn)
- **Objective:** Bootstrap typed React 18 dashboard shell with all 11 spec routes + `/profile` + `/calendar`, header notification slot, Calm Tech UI primitives, and mocked health integration tests.
- **Description:** Scaffold `frontend/` pinning `react@^18.3`, `react-dom@^18.3`, Vite, strict TypeScript, Tailwind CSS, Shadcn UI primitives (`Button`, `Badge`, `Card`, `Skeleton`, `Separator`, `Tooltip`), Lucide icons, TanStack Query, Zustand, React Router, `dompurify`, ESLint (`typescript-eslint`, `eslint-plugin-react-hooks`), Vitest, and `@testing-library/react`. Configure `vite.config.ts` (`/api` → `http://localhost:8000` proxy) and `frontend/vercel.json` (SPA fallback rewrites). Build Calm Tech layout (sidebar with 11 nav items from `MASTER_SPEC.md` §21, header with live `/api/v1/health/ready` status badge + Notification Bell slot + Profile link, `ErrorBoundary`, `*` 404 page, and clean `EmptyState` views for `/`, `/discover`, `/recommended`, `/ppo`, `/resumes`, `/applications`, `/tracker`, `/companies`, `/skill-gaps`, `/analytics`, `/settings`, `/profile`, `/calendar`). Include `lib/sanitize.ts` (DOMPurify + `https?://` link validator). *(Playwright browser binary tests deferred to Phase 4–5 to keep Phase 0 fast and reliable.)*
- **Dependencies:** `P0-02` (runs in parallel with `P0-04`/`P0-05` in isolated branch/worktree)
- **Responsible Agent:** `frontend-engineer` (verified by `qa-engineer`)
- **Files Allowed to Change:** `frontend/**/*`
- **Expected Output:** Buildable, linted, unit-tested React 18 SPA ready for backend integration.
- **Acceptance Criteria:** `npm run typecheck` (`tsc --noEmit`), `npm run lint`, `npm run build`, and `npm test` (Vitest) pass with zero errors; React version pinned to `18.x`; zero mock job data; DOMPurify & URL sanitizer tested.
- **Tests Required:** Vitest + React Testing Library tests covering all routes, `200` healthy vs `503`/unreachable health indicator, loading/error/empty primitives, and DOMPurify/`javascript:` URL rejection, plus `qa-engineer` `STEP G` verification.
- **Status:** `COMPLETED`

### Task `P0-07`: CI Workflow & Final Phase 0 Integration, QA & Security Gate
- **Objective:** Automate backend/frontend checks in GitHub Actions and execute independent Phase 0 integration, QA, and security verification on merged `main`.
- **Description:** Create `.github/workflows/ci.yml` on `ubuntu-latest` with `postgres:18-alpine` service (`pg_isready` healthcheck, port `5432`, `careerpilot_test`), `astral-sh/setup-uv`, `alembic upgrade head` + `alembic check`, `ruff`, `mypy`, `pytest --cov=app`, and frontend `tsc`/`eslint`/`vitest`/`vite build` (`devops-engineer`). Run full integrated local stack verification (Docker Postgres 18 + FastAPI + Vite build/dev proxy `/api/v1/health/ready` live check) via `qa-engineer`, and run baseline `security-reviewer` audit (`ruff --select S`, `uvx pip-audit` / `npm audit --audit-level=high`, `.gitignore`/secret scan, CORS/auth/error-sanitization verification). Export OpenAPI spec to `docs/API_DOCUMENTATION.md` and update `TEST_REPORT.md`, `SECURITY.md`, `TESTING.md`, `IMPLEMENTATION_STATUS.md`, and `CURRENT_PHASE.md`.
- **Dependencies:** `P0-03`, `P0-04`, `P0-05`, `P0-06`
- **Responsible Agent:** `devops-engineer`, `qa-engineer`, `security-reviewer` (+ Coordinator integration check)
- **Files Allowed to Change:** `.github/workflows/ci.yml`, `backend/tests/**/*`, `frontend/tests/**/*`, `docs/API_DOCUMENTATION.md`, `docs/TEST_REPORT.md`, `docs/SECURITY.md`, `docs/TESTING.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`
- **Expected Output:** Validated CI workflow + integrated Phase 0 passing test & security reports with zero critical/high defects.
- **Acceptance Criteria:** All Pytest DB/migration/API/security tests and Vitest/Vite build pass after final integration; live `/api/v1/health/ready` verified against Postgres 18; coverage and command outputs recorded verbatim in `docs/TEST_REPORT.md`.
- **Tests Required:** Full `uv run pytest --cov=app`, Alembic round-trip + `alembic check`, `npm run typecheck && npm run lint && npm test && npm run build`, live FastAPI + Postgres 18 `/api/v1/health/ready` probe, and security dependency/static scans.
- **Status:** `PLANNED`

---

## 3. Parallelism & Dependency Graph for Phase 0

```text
P0-01 (Coordinator: Git Init + Baseline Commit on main + Governance Docs)
  ├──► P0-02 (Architect: 42-Table Blueprint & /api/v1 Contract Lock) [branch]
  │      ├──► P0-04 (Backend Core + Security) ──► P0-05 (Core Alembic 0001) ──┐
  │      └──► P0-06 (Frontend React 18 Calm Tech Shell) ───────────────────────┼──► P0-07 (CI + QA + Security Gate)
  └──► P0-03 (DevOps: Docker PG 18 + .env + scripts/dev.ps1) [branch] ────────┘
```

- **Step 0 (`P0-01`):** `coordinator` creates `main` baseline commit before any branch worktree starts.
- **Parallel Window 1:** `P0-02` (`software-architect`) and `P0-03` (`devops-engineer`) on isolated branches/worktrees (`STEP G` QA check + merge `P0-02`/`P0-03` before Window 2).
- **Parallel Window 2:** `P0-04`→`P0-05` (`backend-engineer`) and `P0-06` (`frontend-engineer`) on isolated branches/worktrees (`STEP G` QA check per branch before merge).
- **Integration Checkpoint (`P0-07`):** `devops-engineer` + `qa-engineer` + `security-reviewer` + Coordinator final Phase 0 inspection.
