# CAREERPILOT AI — PERSISTENT TASK BOARD

**Current Phase:** Phase 1 `IN_PROGRESS` — `P1-03` & `P1-04` Formally Accepted (`5cc5338`, CI `47623109917`); Awaiting Explicit Authorization for `P1-05` / `P1-06`  
**Coordinator:** Lead Orchestrator (CTO)  
**Active Specialists (Phase 1):** `backend-engineer`, `qa-engineer`, `security-reviewer` *(keep `discovery-engineer` inactive until Phase 2)*  
**Status Legend:** `PLANNED` | `READY` | `IN_PROGRESS` | `BLOCKED` | `IN_REVIEW` | `TESTING` | `FAILED` | `COMPLETED`

---

## 1. Milestone Roadmap (Phases 0 – 6)

| Phase | Milestone Name | Scope Summary | Gate Status |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Foundation, Repo, DB & Config | Git init + baseline commit (`main`), `uv`/Python 3.11.3 + Node 22/React 18 skeletons, Docker `postgres:18-alpine` (local PG 18 fallback), core Alembic `0001` migration (5 core tables), CI, health checks, core docs | `COMPLETED` |
| **Phase 1** | Candidate Profile & Resume Ingestion | Alembic `0002`+`0003` (9 candidate + 6 resume = 15 tables), Candidate CRUD + `origin` provenance + verification workflow, hardened deterministic PDF/DOCX + optional AI extraction, explicit-confirm master resume store, Profile & Upload UI (`P1-01`–`P1-08`) | `IN_PROGRESS` (`P1-01`–`P1-04` Accepted) |
| **Phase 2** | Discovery Engine & Company Registry | Alembic `0004` (companies/sources/jobs tables), 100–150 company YAML registry, `BaseSourceAdapter`, Greenhouse/Lever/Ashby/career-page/alert adapters, normalization, dedup/expiration, APScheduler + GHA, `SOURCE_INTEGRATION_GUIDE.md` | `PLANNED` |
| **Phase 3** | Eligibility, AI Matching & PPO Intel | Alembic `0005` (`job_matches`, `ai_analysis_runs`), deterministic eligibility rules, 7-weight scoring, Ollama/ST/Gemini/deterministic fallback, PPO classifier, `AI_MATCHING_DESIGN.md` | `PLANNED` |
| **Phase 4** | Resume Studio & Application Prep | Alembic `0006` (applications/approvals/contacts/follow-ups; extend `resume/repository.py` purge check to `application_documents`), ATS gap analysis, factual DOCX/PDF generator, Strategy Engine, Playwright form preparer, **Human Approval State Machine**, Playwright E2E harness, `APPLICATION_AUTOMATION.md` | `PLANNED` |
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
- **Status:** `COMPLETED`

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
- **Status:** `COMPLETED`

### Task `P0-06`: Frontend Calm Tech Shell (Pinned React 18 + Vite + TS + Tailwind + Shadcn)
- **Objective:** Bootstrap typed React 18 dashboard shell with all 11 spec routes + `/profile` + `/calendar`, header notification slot, Calm Tech UI primitives, and mocked health integration tests.
- **Description:** Scaffold `frontend/` pinning `react@^18.3`, `react-dom@^18.3`, Vite, strict TypeScript, Tailwind CSS, Shadcn UI primitives (`Button`, `Badge`, `Card`, `Skeleton`, `Separator`, `Tooltip`), Lucide icons, TanStack Query, Zustand, React Router, `dompurify`, ESLint (`typescript-eslint`, `eslint-plugin-react-hooks`), Vitest, and `@testing-library/react`. Configure `vite.config.ts` (`/api` → `http://localhost:8000` proxy) and `frontend/vercel.json` (SPA fallback rewrites). Build Calm Tech layout (sidebar with 11 nav items from `MASTER_SPEC.md` §21, header with live `/api/v1/health/ready` status badge + Notification Bell slot + Profile link, `ErrorBoundary`, `*` 404 page, and clean `EmptyState` views for `/`, `/discover`, `/recommended`, `/ppo`, `/resume-studio`, `/applications`, `/tracker`, `/companies`, `/skill-gap`, `/analytics`, `/settings`, `/profile`, `/calendar`). Include `lib/sanitize.ts` (DOMPurify + `https?://` link validator). *(Playwright browser binary tests deferred to Phase 4–5 to keep Phase 0 fast and reliable.)*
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
- **Status:** `COMPLETED`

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

---

## 4. Phase 1 Detailed Task Breakdown (`P1-01` – `P1-08`)

> **Phase 1 Non-Negotiable Rules (`MASTER_SPEC.md` §3, §13, §17, §25, §29):**
> 1. **Zero Fabrication:** Never invent candidate qualifications, experience, projects, achievements, CGPA/marks, or certifications.
> 2. **Strict Extracted vs. Verified Separation:** Parsed resume items are staged with `is_verified = FALSE` (`verified_at = NULL`) and must never overwrite existing `is_verified = TRUE` candidate records without explicit human action.
> 3. **Master Resume Preservation:** Original uploaded files are preserved privately; the active master resume (`is_master = TRUE`) is never overwritten automatically and cannot be deleted while active.
> 4. **Private Candidate Documents:** Stored outside static routes under `STORAGE_ROOT` with `resolve_safe_storage_path()`, authenticated access (`require_auth`), and no transmission to external AI unless `external_ai_consent = TRUE`.
> 5. **Optional AI + Deterministic Fallback:** Full PDF/DOCX text, section, skill, and profile extraction must work deterministically without Ollama or Gemini.

### Task `P1-01`: Phase 1 Contract Reconciliation, Security Rules & Dependency Lock
- **Objective:** Reconcile `CandidateAchievement` schema/API discrepancies, lock candidate provenance (`origin`) and resume privacy/ZIP-bomb/retention rules, and lock `pypdf`, `python-docx`, and `python-multipart` dependencies before modifying application code.
- **Description:** Consult `software-architect`, `backend-engineer`, `ai-engineer`, `qa-engineer`, and `security-reviewer`. Normalize `candidate_achievements` (`ADR-007`, making 9 Candidate / 43 Total tables and 15 Phase 1 tables in `0002`), lock `origin` (`SYSTEM_SEEDED`|`USER_ENTERED`|`RESUME_EXTRACTED`|`AI_SUGGESTED`) + `is_verified`/`verified_at` across all candidate models (`ADR-008`), require explicit `/set-master` (`confirm_master_designation: true`) even for the first master resume, document DOCX ZIP-bomb bounds, encrypted/malformed `422`/`FAILED` safety, server-side UUID filenames, zero-PII/content logging, and soft-delete + physical file retention (`file_purged_at`). Move `pypdf` and `python-docx` into core dependencies alongside `python-multipart` in `backend/pyproject.toml` and update `backend/uv.lock`.
- **Dependencies:** Phase 0 completed (`P0-07`) and Conditional Phase 1 Authorization (`P1-01`).
- **Responsible Agent:** `software-architect` + `backend-engineer` (signed off by `qa-engineer` & `security-reviewer`)
- **Files Allowed to Change:** `backend/pyproject.toml`, `backend/uv.lock`, `docs/DECISIONS.md`, `docs/API_DESIGN.md`, `docs/DATABASE_SCHEMA.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/TASK_BOARD.md`, `docs/TEST_REPORT.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`
- **Expected Output:** Updated `uv.lock` with `pypdf`, `python-docx`, `python-multipart`, reconciled 43-table contracts (`ADR-007`, `ADR-008`), verified Phase 0 regression checks, and mandatory `P1-01` acceptance report (pausing before `P1-02`).
- **Acceptance Criteria:** `uv sync --frozen` resolves cleanly for Python 3.11.3; `pip-audit`, `ruff`, `mypy`, and existing 37 Phase 0 Pytest tests + 30 Frontend Vitest tests remain green; `CandidateAchievement` and all §2/§3 conditional requirements are reconciled and signed off by QA & Security.
- **Tests Required:** `uv run --no-sync ruff check app tests alembic`, `uv run --no-sync ruff check --select S app tests alembic`, `uv run --no-sync mypy app`, Phase 0 regression `pytest`, `uvx pip-audit`, and frontend `typecheck`/`lint`/`test`/`build`.
- **Status:** `COMPLETED`

### Task `P1-02`: Phase 1 SQLAlchemy 2.0 Models & Alembic Migrations `0002`–`0003` (15 Tables)
- **Objective:** Implement the 15 locked Phase 1 tables (`9` Candidate + `6` Resume) in SQLAlchemy 2.0 and verify forward/rollback/drift-free Alembic migrations `0002_candidate_and_resume_schema` + `0003_candidate_seed_precision` against PostgreSQL 18.
- **Description:** Implement `backend/app/modules/candidate/models.py` (`CandidateProfile` with nullable `email`, `CandidatePreference`, `CandidateAvailability`, `CandidateSkill`, `CandidateProject`, `CandidateEducation` with nullable `active_backlogs` and `expected_graduation_month`/`expected_graduation_year`, `CandidateExperience`, `CandidateCertification`, `CandidateAchievement`), `backend/app/modules/candidate/seed.py` (idempotent `SYSTEM_SEEDED`, `is_verified=False`, precision-faithful defaults: `Harshit Soni`, `B.Tech Computer Science and Engineering`, `Medicaps University`, `2023-2027`, expected graduation June `2027`, with unconfirmed `email`, `current_city`, `current_state`, exact `start_date`/`graduation_date`, `cgpa`, `percentage`, and `active_backlogs` left `None`), and `backend/app/modules/resume/models.py` (`Resume`, `ResumeSection`, `ResumeSkill`, `ResumeAnalysis`, `ResumeJobMapping`, `GeneratedDocument`). Import both in `backend/alembic/env.py` and keep `0002_candidate_and_resume_schema.py` immutable while appending incremental revision `0003_candidate_seed_precision.py` (`ADR-009`).
- **Dependencies:** `P1-01` (requires Product Owner review before starting)
- **Responsible Agent:** `backend-engineer` (sole Alembic migration author; verified by `qa-engineer`)
- **Files Allowed to Change:** `backend/app/modules/candidate/{models,seed}.py`, `backend/app/modules/resume/models.py`, `backend/alembic/env.py`, `backend/alembic/versions/{0002_candidate_and_resume_schema,0003_candidate_seed_precision}.py`, `backend/tests/integration/{test_phase1_migrations,test_migrations_and_core_models}.py`
- **Expected Output:** Reversible `0002`+`0003` migrations creating all 15 Phase 1 tables (total 20 tables across `0001`–`0003`).
- **Acceptance Criteria:** `alembic upgrade head`, `downgrade 0002_candidate_and_resume_schema`, `downgrade 0001_initial_core_schema`, `upgrade head`, and `alembic check` succeed cleanly on PG 18 `careerpilot_test`; `uq_resumes_single_active_master`, `ck_*_origin`, `ck_*_verified_at`, `ck_candidate_education_*`, and `uq_candidate_profiles_single_active` enforced at DB level; GitHub Actions CI passes on `main`.
- **Tests Required:** Alembic `0002`+`0003` round-trip (`upgrade` -> `check` -> `downgrade 0002` -> `upgrade` -> `downgrade 0001` -> `upgrade` -> `check`), populated-DB fail-closed `0003` downgrade tests (`email IS NULL`, `active_backlogs IS NULL`, `expected_graduation_month/year` preservation), constraint `IntegrityError` tests, precision-faithful seed test, GitHub Actions CI verification, and `qa-engineer` + `security-reviewer` verification.
- **Status:** `COMPLETED`

### Task `P1-03`: Candidate Profile Management & Verification API (`/api/v1/candidate`)
- **Objective:** Implement complete protected CRUD, editable initial Medicaps profile seeding (`SYSTEM_SEEDED`, `is_verified=False`), and explicit human verification workflow for all 9 candidate models.
- **Description:** Implement `backend/app/modules/candidate/{schemas,repository,service,router}.py` and register router in `backend/app/main.py`. Support all endpoints in `API_DESIGN.md` §4.1 (`GET/PUT /profile`, `POST /profile/verify`, `GET/PUT /preferences`, `POST /preferences/verify`, CRUD `/availability`, `/skills`, `/projects`, `/education`, `/experience`, `/certifications`, `/achievements`, and `POST /{section}/{item_id}/verify`), all guarded by `Depends(require_auth)`. Validate `github_url`, `portfolio_url`, `linkedin_url`, `repo_url`, `live_url`, `credential_url`, and achievement `url` via `validate_http_url()`. Compute profile `completeness_score` from verified records, enforce `origin` state transitions (editing a verified record clears `is_verified=False, verified_at=None` unless re-verified), never invent qualifications, and record mutations + verification provenance in `audit_logs`.
- **Dependencies:** `P1-02` (runs in parallel with `P1-04` on isolated worktree)
- **Responsible Agent:** `backend-engineer` (verified by `qa-engineer`, audited by `security-reviewer`)
- **Files Allowed to Change:** `backend/app/modules/candidate/{__init__,schemas,repository,service,router}.py`, `backend/app/main.py`, `backend/tests/unit/test_candidate_service.py`, `backend/tests/integration/test_candidate_api.py`
- **Expected Output:** Full protected `/api/v1/candidate` CRUD + verification API passing unit and PG 18 integration tests.
- **Acceptance Criteria:** Unauthenticated requests return `401`; unsafe URLs return `422`; all initial fields are editable and `is_verified=False`; creating/staging items never auto-sets `is_verified=True`; verification populates `verified_at` and writes `audit_logs`.
- **Tests Required:** Unit tests for skill normalization, completeness scoring, provenance reset on edit, and URL validation; API integration tests for `401`/`403`/CRUD/explicit `verify`+`unverify` transitions/`candidate_achievements`/audit entries; `qa-engineer` `STEP G`.
- **Status:** `COMPLETED` *(Formally Accepted on `main` commit `5cc53383e7dcdae7700dc9d726747d2c4d1b55b0`; GitHub Actions CI run `47623109917` passed)*

### Task `P1-04`: Secure Private Resume Storage, Upload & Version Management (`/api/v1/resumes`)
- **Objective:** Implement hardened private resume upload (with ZIP-bomb & encryption guards), SHA-256 hashing, explicit-confirmation master designation, safe non-master deletion retention, and authenticated downloads.
- **Description:** Implement `backend/app/modules/resume/{storage,schemas,repository,service,router}.py` and register router in `backend/app/main.py` (all routes protected by `Depends(require_auth)`). Enforce `10 MiB` (`10,485,760` bytes) bounded streaming upload limit (`413`), MIME allowlist (`application/pdf`, DOCX), actual file magic-byte verification (`%PDF-`, `PK\x03\x04`), DOCX ZIP-bomb bounds (`<= 250` entries, `<= 25 MiB` total decompressed size verified via bounded chunked reads, `<= 10 MiB` per entry, `<= 100:1` compression ratio, `[Content_Types].xml` + `word/document.xml`), and clean `422` rejection of encrypted PDFs (`PdfReader.is_encrypted`), OLE2 encrypted files (`\xD0\xCF\x11\xE0`), and malformed archives. Persist files privately under `STORAGE_ROOT/resumes/<candidate_id>/<uuid4>.<ext>` using `resolve_safe_storage_path()` (never trusting `original_filename` as a path; zero logging of raw bytes or PII). Uploads ALWAYS set `is_master=False`. Implement `POST /resumes/{id}/set-master` (`{ "confirm_master_designation": true }`) executing atomic swap + archiving prior master while preserving files, `DELETE /resumes/{id}` (`409` on active master; soft-deletes non-master, purges unreferenced physical bytes with `file_purged_at`, preserves `source_resume_id` DB row), and `GET /resumes/{id}/download` (`Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`, `404` if soft-deleted/purged).
- **Dependencies:** `P1-02` (runs in parallel with `P1-03` on isolated worktree)
- **Responsible Agent:** `backend-engineer` (verified by `qa-engineer`, audited by `security-reviewer`)
- **Files Allowed to Change:** `backend/app/modules/resume/{__init__,storage,schemas,repository,service,router}.py`, `backend/app/main.py`, `backend/tests/unit/test_resume_storage.py`, `backend/tests/integration/test_resume_upload_and_versions.py`
- **Expected Output:** Hardened private upload, versioning, explicit master designation, safe retention, and authenticated download endpoints under `/api/v1/resumes`.
- **Acceptance Criteria:** Rejects >10 MiB (`413`), ZIP bombs (`422`), encrypted PDF/DOCX (`422`), spoofed MIME/magic bytes (`422`), and traversal filenames; preserves active master and original files; `set-master` requires explicit confirmation even for the first master; `DELETE` on active master returns `409`; zero content/PII in logs; unauthenticated access returns `401`.
- **Tests Required:** Storage traversal, ZIP-bomb mock, encrypted PDF/DOCX, and magic-byte spoof unit tests; integration tests for upload (`is_master=False`), deterministic baseline section persistence, explicit `set-master` atomic swap, `archive`, `409` master-delete guard, non-master physical purge retention, and `GET /resumes/{id}/download` streaming + headers; `qa-engineer` `STEP G`.
- **Status:** `COMPLETED` *(Formally Accepted on `main` commit `5cc53383e7dcdae7700dc9d726747d2c4d1b55b0`; GitHub Actions CI run `47623109917` passed. Deferred Phase 4 requirement: extend purge-reference check in `resume/repository.py` to inspect `application_documents` before extending physical file purge logic.)*

### Task `P1-05`: Deterministic PDF/DOCX Extraction, Optional AI Assist & Staged Profile Import
- **Objective:** Extract text, structured sections, skills, and candidate items deterministically from PDF/DOCX resumes, add consent-gated optional AI enrichment (`POST /resumes/{id}/extract`), and stage unverified imports (including `achievements`) into candidate tables.
- **Description:** Implement `backend/app/modules/resume/{extractor,ai_extractor,skill_taxonomy}.py` (`ai-engineer`), wire parsing, `POST /resumes/{id}/extract`, and `POST /api/v1/candidate/profile/import-resume/{resume_id}` into `resume/service.py` and `candidate/service.py`. Use `pypdf` and `python-docx` (paragraphs + tables) for deterministic offline parsing into `resume_sections`, `resume_skills`, and `resumes.parsed_payload` (zero PII/resume-text logging). Add optional AI enrichment (`Ollama` local or `Gemini` only when `GEMINI_ENABLED=true` AND `system_settings.ai_provider_config.external_ai_consent == true` AND per-request `allow_external_ai == true`) via strict Pydantic JSON schemas grounded against `parsed_text`, automatically falling back to deterministic extraction on unavailable/timeout/ungrounded outputs. Ensure `import-resume/{resume_id}` stages items across all 6 verifiable sections (`skills`, `projects`, `education`, `experience`, `certifications`, `achievements`) with `origin='RESUME_EXTRACTED'|'AI_SUGGESTED'`, `is_verified=False`, `verified_at=None`, `source_resume_id=resume_id`, **never** alters existing `is_verified=True` records, and logs import counts + skipped verified items to `audit_logs`.
- **Dependencies:** `P1-03`, `P1-04`
- **Responsible Agent:** `ai-engineer` (coordinating with `backend-engineer`; verified by `qa-engineer` & `security-reviewer`)
- **Files Allowed to Change:** `backend/app/modules/resume/{extractor,ai_extractor,skill_taxonomy,service,router}.py`, `backend/app/modules/candidate/service.py`, `backend/tests/fixtures/*`, `backend/tests/unit/test_resume_extractor.py`, `backend/tests/integration/test_resume_extraction_and_import.py`
- **Expected Output:** Deterministic PDF/DOCX extractor, consent-gated AI adapter with mocked LLM tests, and safe unverified profile staging endpoint.
- **Acceptance Criteria:** Full extraction & import passes offline with `OLLAMA_ENABLED=false` & `GEMINI_ENABLED=false`; Gemini call is blocked unless all 3 consent checks pass; staged items always start `is_verified=False`; verified candidate records are untouched; zero invented items; malformed/encrypted files safely record sanitized `parse_status='FAILED'` without raw content logs.
- **Tests Required:** Deterministic fixture PDF & DOCX parsing tests (incl. corrupted/encrypted file sanitized `FAILED` status), mocked Ollama/Gemini enrichment + fallback + 3-gate consent tests, ungrounded-item rejection tests, and `import-resume` non-overwrite integration tests (including `achievements`); `qa-engineer` `STEP G`.
- **Status:** `READY` *(Not started — Awaiting explicit Product Owner authorization)*

### Task `P1-06`: Candidate Profile, Verification Queue & Auth UI (`/profile`)
- **Objective:** Implement single-user login/session UX and the full editable Candidate Profile & Verification Queue UI on `/profile`.
- **Description:** Build `frontend/src/components/auth/` (Login/Unlock form + session hook `use-auth.ts` integrating with `AppShell` `401` state, `/api/v1/auth/login`, `/logout`, `/session`), `frontend/src/hooks/use-candidate.ts`, `frontend/src/components/candidate/` (`ProfileOverviewForm`, `PreferencesAvailabilityForm`, `CandidateSectionCard` for Education, Skills, Projects, Experience, Certifications, Achievements), and `frontend/src/pages/CandidateProfilePage.tsx`. Display `origin` provenance badges (`System Seeded`, `User Entered`, `Resume Extracted`, `AI Suggested`) alongside **`Verified`** vs **`Pending Verification`** states with explicit **Verify**, **Edit & Verify**, and **Remove** actions, and validate all external URLs (`sanitizeExternalUrl`).
- **Dependencies:** `P1-03` (runs in parallel with `P1-05` after `/api/v1/candidate` contract/endpoints are merged)
- **Responsible Agent:** `frontend-engineer` (verified by `qa-engineer`)
- **Files Allowed to Change:** `frontend/src/pages/CandidateProfilePage.tsx`, `frontend/src/components/candidate/**/*`, `frontend/src/components/auth/**/*`, `frontend/src/hooks/{use-auth,use-candidate}.ts`, `frontend/src/lib/api-client.ts`, `frontend/src/pages/routes.tsx`, `frontend/src/components/layout/AppShell.tsx`, `frontend/tests/candidate-profile.test.tsx`
- **Expected Output:** Interactive `/profile` workspace and auth flow in Calm Tech React 18 UI.
- **Acceptance Criteria:** `npm run typecheck`, `lint`, `test`, and `build` pass; unauthenticated access prompts login cleanly; Medicaps initial fields show `System Seeded` / unverified until verified and remain editable; extracted items visually indicate `origin` and unverified status until explicitly verified by user action.
- **Tests Required:** Vitest + RTL tests covering auth login/logout flow, profile/preferences editing, section CRUD (incl. Achievements), and unverified-to-verified UI transition; `qa-engineer` `STEP G`.
- **Status:** `PLANNED` *(Not started — Awaiting explicit Product Owner authorization)*

### Task `P1-07`: Resume Upload, Version Manager & Extraction Preview UI (`/resume-studio` Phase 1)
- **Objective:** Implement the Phase 1 Resume Upload, Version List, Explicit Master Designation/Replacement Modal, Authenticated Download, and Staged Import UI on `/resume-studio`.
- **Description:** Build `frontend/src/hooks/use-resumes.ts`, `frontend/src/components/resumes/` (`ResumeUploadDropzone`, `ResumeVersionList`, `ResumeExtractionPreview`, `SetMasterConfirmModal`), and `frontend/src/pages/ResumeStudioPage.tsx` (Phase 1 scope; Phase 4 adds tailoring/DOCX-PDF generation). Enforce `.pdf`/`.docx` + `<= 10 MiB` pre-checks, upload as non-master (`is_master=false`), guard even first-time master designation and replacement behind `SetMasterConfirmModal`, disable delete on active master, display RFC 7807 validation messages, stream downloads via authenticated `fetch` -> `Blob`, and let the user trigger optional consent-gated extraction or **"Stage Extracted Items to Profile (Unverified)"** linking to `/profile`.
- **Dependencies:** `P1-04`, `P1-05`, `P1-06`
- **Responsible Agent:** `frontend-engineer` (verified by `qa-engineer`)
- **Files Allowed to Change:** `frontend/src/pages/ResumeStudioPage.tsx`, `frontend/src/components/resumes/**/*`, `frontend/src/hooks/use-resumes.ts`, `frontend/src/pages/routes.tsx`, `frontend/tests/resume-studio.test.tsx`
- **Expected Output:** Complete Phase 1 `/resume-studio` UI connected to `/api/v1/resumes` and `/api/v1/candidate/profile/import-resume/{id}`.
- **Acceptance Criteria:** `typecheck`, `lint`, `test`, and `build` pass; uploaded resumes start non-master; master badge and non-deletable master guard enforced in UI; `Blob` download uses auth credentials; staged import clearly communicates unverified status.
- **Tests Required:** Vitest + RTL tests covering file validation, version rendering, `Set as Master` confirmation dialog (initial & replace), master delete disabled state, extraction preview, and staged import action; `qa-engineer` `STEP G`.
- **Status:** `PLANNED` *(Not started — Awaiting explicit Product Owner authorization)*

### Task `P1-08`: Phase 1 Integrated Verification, Security Audit, OpenAPI Sync & Gate
- **Objective:** Execute full Phase 1 end-to-end verification across PostgreSQL 18, FastAPI, React 18 frontend, CI, QA, and Security before Phase 1 closeout.
- **Description:** Run complete backend (`ruff`, `ruff --select S`, `mypy`, `alembic upgrade/check/downgrade/upgrade` on `0002`, `pytest --cov=app`) and frontend (`typecheck`, `lint`, `vitest`, `vite build`) suites, plus live full-stack verification (PostgreSQL 18 + FastAPI + built frontend: login -> edit `SYSTEM_SEEDED` profile -> upload PDF & DOCX as non-master -> explicit `set-master` confirm -> verify master preserved -> deterministic extract -> stage unverified items incl. achievements -> verify on `/profile` -> verify `is_verified=True` non-overwrite -> authenticated download). `security-reviewer` conducts Phase 1 audit (upload magic bytes, DOCX ZIP-bomb/encryption rejection, traversal containment, zero-PII logging, private download headers, external-AI 3-gate consent enforcement, zero unverified-to-verified bleed). Re-export `docs/API_DOCUMENTATION.md` and update `TEST_REPORT.md`, `SECURITY.md`, `DEFECT_LOG.md`, `IMPLEMENTATION_STATUS.md`, `CURRENT_PHASE.md`, and `TASK_BOARD.md`. Push to `origin/main` and confirm GitHub Actions CI passes.
- **Dependencies:** `P1-02`, `P1-03`, `P1-04`, `P1-05`, `P1-06`, `P1-07`
- **Responsible Agent:** `qa-engineer`, `security-reviewer`, `devops-engineer` (+ Coordinator final gate)
- **Files Allowed to Change:** `backend/tests/**/*`, `frontend/tests/**/*`, `.github/workflows/ci.yml` (if needed), `docs/API_DOCUMENTATION.md`, `docs/TEST_REPORT.md`, `docs/SECURITY.md`, `docs/DEFECT_LOG.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md`, `docs/TASK_BOARD.md`
- **Expected Output:** Integrated, QA/Security-approved Phase 1 milestone with green local & GitHub Actions CI runs.
- **Acceptance Criteria:** Zero critical/high defects; `0002` Alembic round-trip + drift check green on PG 18; `pip-audit`/`npm audit` clean; live E2E Phase 1 workflow verified; `origin/main` synchronized with green CI.
- **Tests Required:** Full `pytest --cov=app`, Alembic `0002` round-trip + `check`, `npm run typecheck && lint && test && build`, live PG 18 + FastAPI E2E probe, security dependency/static scans, and CI run verification.
- **Status:** `PLANNED` *(Not started — Awaiting explicit Product Owner authorization)*

---

## 5. Phase 1 Parallelism & Dependency Graph

```text
P1-01 (Reconciled Contracts + Security/Provenance Rules + Dependency Lock) ──► [PO Review Gate]
  └──► P1-02 (Models + Alembic 0002: 15 Candidate/Resume Tables)
         ├──► P1-03 (Candidate CRUD & Verification API) ──┬──► P1-05 (PDF/DOCX + Optional AI Extract + Import) ──┐
         │                                                └──► P1-06 (Frontend /profile & Auth UI) ────────────────┼──► P1-07 (Frontend /resume-studio UI) ──► P1-08 (Phase 1 QA & Security Gate)
         └──► P1-04 (Hardened Upload, Explicit Master, Retention) ─────────────────────────────────────────────────┘
```

- **Parallel Window 1:** `P1-03` (Candidate API) and `P1-04` (Resume Storage/Upload API) on isolated branches/worktrees once `P1-02` merges.
- **Parallel Window 2:** `P1-05` (`ai-engineer` + `backend-engineer` Extraction/Import) and `P1-06` (`frontend-engineer` `/profile` & Auth UI) on isolated worktrees once `P1-03` & `P1-04` pass `STEP G`.
- **Sequential Closeout:** `P1-07` (`/resume-studio` UI) -> `P1-08` (Integrated QA, Security, OpenAPI & CI Gate).
