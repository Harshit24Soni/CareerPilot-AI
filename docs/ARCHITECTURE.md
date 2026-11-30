# CAREERPILOT AI — SYSTEM ARCHITECTURE & ENGINEERING GOVERNANCE

**Status:** Proposed (Awaiting Human Product Owner Approval before Phase 0 Execution)  
**Author:** Lead Orchestrator (CTO)  
**Last Updated:** 2026-11-27

---

## 1. Workspace & Environment Assessment

### 1.1 Current Repository State
- `docs/MASTER_SPEC.md` (1,065 lines) — Authoritative product specification.
- `docs/ORCHESTRATOR_INSTRUCTIONS.md` (346 lines) — Multi-agent governance and quality gates.
- `.gitignore` (0 bytes, empty).
- `README.md` (0 bytes, empty).
- **Git Status:** Not yet initialized (no `.git` directory).

### 1.2 Verified Local Toolchain (Windows)
| Tool | Detected Version / Path | Notes & Caveats |
| :--- | :--- | :--- |
| Git | `2.56.1.windows.1` | Ready for `git init` in Phase 0 (`P0-01`). |
| Python 3.11 | `3.11.3` (`C:\Users\harsh\AppData\Local\Programs\Python\Python311\python.exe`) | **Important:** `WindowsApps\python.exe` shadows `python` on `PATH`. Use `uv` or explicit Python 3.11 `.venv` for all backend tooling. |
| `uv` | `C:\Users\harsh\.local\bin\uv.exe` | Preferred fast virtual environment & package manager pinned to Python 3.11. |
| Node.js / npm | `v22.14.0` / `11.11.1` | Ready for Vite + React 18 + TypeScript + Playwright. |
| PostgreSQL CLI | `psql.exe` (PostgreSQL 18 at `C:\Program Files\PostgreSQL\18\bin\psql.exe`) | Local PostgreSQL 18 service available as **fallback**. |
| Docker | `docker.exe` (`DockerDesktop`) | **Default local dev DB:** Docker Compose pinned to **`postgres:18-alpine`** (host port `${POSTGRES_PORT:-5433}:5432` to avoid port `5432` conflict with local PG 18). |
| Ollama / `gh` CLI | Not detected on `PATH` | Must verify whether Ollama is installed elsewhere or needs installation; deterministic fallback keeps app functional without Ollama. |

---

## 2. Multi-Agent Orchestration Model & Team Organization

### 2.1 Available Antigravity Capabilities
1. **Coordinator-Managed Subagents (`define_subagent`, `invoke_subagent`, `send_message`, `manage_subagents`)**: Define persistent role-scoped specialists, launch them on demand with isolated Git workspaces (`Workspace="branch"` or `"share"` for writers; `"inherit"` for read-only reviewers), and coordinate via direct messages.
2. **Programmatic Workflows (`run_workflow`)**: Python-scripted `parallel`, `pipeline`, and `phase` orchestration for deterministic fan-out/fan-in tasks (e.g., cross-module contract checks, multi-suite test verification, static code review).
3. **Built-in Specialists**: `research` (read-only codebase/web exploration) and `browser` (Chrome DevTools live frontend/E2E verification).
4. **Swarm Mode (`/swarm`) & Teamwork (`/teamwork`)**: User-triggered chat modes. In this environment, `/swarm` cannot be initiated autonomously without explicit user invocation.

### 2.2 Selected Mode: Coordinator-Driven Teamwork (Subagent Orchestration)
**Decision:** Use **Coordinator-Driven Teamwork** (`define_subagent` + `invoke_subagent` + `run_workflow`) rather than Swarm mode.

**Rationale:**
- `ORCHESTRATOR_INSTRUCTIONS.md` mandates a hub-and-spoke CTO/Orchestrator model with strict task decomposition, consultation *before* coding, locked shared contracts, and sequential quality gates (`STEP A`–`STEP K`).
- CareerPilot AI has tightly coupled cross-layer contracts (PostgreSQL schema ↔ Pydantic/FastAPI APIs ↔ TypeScript/TanStack Query UI ↔ Discovery/AI engines). Flat peer-to-peer Swarm messaging risks schema drift and conflicting edits.
- Isolated `branch`/`share` workspaces per writing subagent guarantee zero concurrent file collisions while letting the Orchestrator review diffs before merging into `main`.

### 2.3 Specialized Agent Roster (8 Specialists + Coordinator)

| Role ID | Title | Primary Responsibilities | Tool Scope & Workspace Mode | Model Tier Policy |
| :--- | :--- | :--- | :--- | :--- |
| `coordinator` | Lead Orchestrator (CTO) | Task allocation, dependency locking, interface arbitration, `DECISIONS.md`, integration merges, quality gates | Full control (current session) | High reasoning |
| `software-architect` | Software Architect | System design, PostgreSQL ERD, API contracts, module boundaries, ADRs | Read-only + design docs (`inherit`) | High reasoning (`inherit` / `pro`) |
| `backend-engineer` | Backend Engineer | FastAPI routes, SQLAlchemy 2.0 models, Alembic migrations, core services, auth/audit | Write tools (`branch` / `share`) | Standard (`inherit`) |
| `frontend-engineer` | Frontend Engineer | React 18, Vite, TypeScript, Tailwind, Shadcn UI, TanStack Query, Zustand, Calm Tech UI | Write tools (`branch` / `share`) | Standard (`inherit`) |
| `discovery-engineer` | Discovery Engineer | ATS adapters (Greenhouse, Lever, Ashby, Workday), career-page/alert ingestion, normalization, dedup | Write tools (`branch` / `share`) | Standard (`inherit`) |
| `ai-engineer` | AI Engineer | Deterministic eligibility, 7-weight matching, Ollama/Gemini/Sentence-Transformers, PPO evidence, resume NLP/DOCX/PDF | Write tools (`branch` / `share`) | High reasoning (`inherit` / `pro`) |
| `qa-engineer` | QA Engineer | Pytest suites, API contract tests, Vitest/Playwright E2E tests, coverage & defect logging | Write tools scoped to `tests/` (`branch` / `inherit`) | `flash` / `inherit` |
| `security-reviewer` | Security Reviewer | OWASP/SQLi/XSS/prompt-injection checks, secret hygiene, human-approval enforcement, dependency audits | Read-only + audit commands (`inherit`) | High reasoning (`inherit` / `pro`) |
| `devops-engineer` | DevOps Engineer | Docker Compose, GitHub Actions CI & scheduled discovery, Supabase/Vercel configs, env templates | Write tools (`branch` / `share`) | `flash` / `inherit` |

---

## 3. File Ownership & Module Boundaries

No agent may modify files outside its assigned scope without explicit Orchestrator task authorization.

| Path / Module | Primary Owner | Consulted / Secondary | Locked? |
| :--- | :--- | :--- | :--- |
| `docs/MASTER_SPEC.md`, `docs/ORCHESTRATOR_INSTRUCTIONS.md` | Human Owner | Coordinator (read-only) | **Yes (Immutable specs)** |
| `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/TASK_BOARD.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/CURRENT_PHASE.md` | Coordinator | `software-architect` | **Orchestrator-managed** |
| `docs/DATABASE_SCHEMA.md`, `docs/API_DESIGN.md`, `docs/API_DOCUMENTATION.md` | `software-architect` (contracts); `backend-engineer` (OpenAPI export) | `backend-engineer`, `frontend-engineer`, `ai-engineer`, `discovery-engineer` | **Locked after sign-off** |
| `docs/SOURCE_INTEGRATION_GUIDE.md` | `discovery-engineer` (Phase 2) | `software-architect` | Phase 2 |
| `docs/AI_MATCHING_DESIGN.md` | `ai-engineer` (Phase 3) | `software-architect` | Phase 3 |
| `docs/APPLICATION_AUTOMATION.md` | `backend-engineer` + `ai-engineer` (Phase 4) | `security-reviewer`, `software-architect` | Phase 4 |
| `docs/TEST_REPORT.md`, `docs/DEFECT_LOG.md`, `docs/TESTING.md` | `qa-engineer` | Coordinator | **QA-managed** |
| `docs/SECURITY.md` | `security-reviewer` | Coordinator | **Security-managed** |
| `docs/DEPLOYMENT.md`, `docs/DEPLOYMENT_STATUS.md`, `.github/workflows/*`, `infra/docker-compose.yml`, `.env.example` | `devops-engineer` | `backend-engineer`, `frontend-engineer`, `security-reviewer` | Per-task |
| `backend/app/core/*`, `backend/app/main.py`, `backend/pyproject.toml`, `backend/alembic/*` | `backend-engineer` (sole Alembic migration author) | `software-architect`, `security-reviewer` | Per-task |
| `backend/app/modules/{candidate,companies,jobs,applications,notifications,analytics,audit}/*` | `backend-engineer` | `software-architect` | Per-task |
| `backend/app/modules/{sources,discovery}/*` | `discovery-engineer` | `backend-engineer`, `software-architect` | Per-task |
| `backend/app/modules/{matching,eligibility,resume}/*` (incl. `matching/ppo/`) | `ai-engineer` (via `sources` HTTP & `jobs` service interfaces) | `backend-engineer`, `software-architect` | Per-task |
| `backend/tests/*` | `qa-engineer` (with unit tests co-authored by feature owner, verified by QA) | Relevant feature engineer | Per-task |
| `frontend/src/*`, `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json` | `frontend-engineer` | `software-architect`, `backend-engineer` | Per-task |
| `frontend/tests/*`, `e2e/*` | `qa-engineer` | `frontend-engineer` | Per-task |

---

## 4. Inter-Agent Communication, Consultation & Git Strategy

### 4.1 Consultation Protocol
Before implementing any cross-boundary feature, the Orchestrator convenes a targeted consultation (via `send_message` / `invoke_subagent` with compact summaries, never raw log dumps):
- **Database Schema / Migration Changes:** `software-architect` + `backend-engineer` + `discovery-engineer` + `ai-engineer` + `qa-engineer`.
- **Frontend ↔ Backend API Changes:** `software-architect` + `backend-engineer` + `frontend-engineer` + `qa-engineer`.
- **AI / Scoring / PPO / Resume Changes:** `software-architect` + `ai-engineer` + `backend-engineer` + `qa-engineer`.
- **Approval Gate / Auth / Scraping / External Data:** `security-reviewer` + `software-architect` + owning engineer.

Disagreements are resolved solely by the Lead Orchestrator and recorded as numbered Architecture Decision Records (ADRs) in `docs/DECISIONS.md`.

### 4.2 Mandatory Task Loop (`STEP A` – `STEP K`)
Every task on `TASK_BOARD.md` executes:
1. **A–D (Plan):** Understand spec, inspect code, consult impacted specialists, confirm plan & file scope.
2. **E–F (Build & Self-Test):** Implement in isolated workspace (`branch` / `share`); run local automated tests against isolated test fixtures/`TEST_DATABASE_URL` (`careerpilot_test`, never dev DB).
3. **G–H (Independent Verification):** For every code/infra task (`P0-03`–`P0-06` and onward), Coordinator hands off the exact candidate branch/worktree path to `qa-engineer` for independent verification (`STEP G`) before merging to `main`; `security-reviewer` audits sensitive changes.
4. **I–J (Defect Loop):** Log failures in `docs/DEFECT_LOG.md` with `Task ID`, `Branch`, `Round (1/3..3/3)`, and `Escalation Triggered`; **maximum 3 automatic correction rounds** before flipping status to `BLOCKED`/`FAILED` and escalating to the Human Owner.
5. **K (Integrate):** Coordinator inspects diff + actual test outputs, updates `TASK_BOARD.md`, `TEST_REPORT.md`, & `IMPLEMENTATION_STATUS.md`, and merges to `main`.

### 4.3 Git & Integration Strategy
- **Initialization (`P0-01`):** Coordinator initializes Git (`git init -b main`), configures `.gitignore` and `.python-version` (`3.11.3`), and creates the **initial baseline commit on `main`** *before* invoking any `Workspace="branch"`/`"share"` subagent (worktrees require a non-unborn `HEAD`). Never commit secrets (`.env`, local resumes, DB dumps, `.venv`, `node_modules`).
- **Branching:**
  - `main`: Always buildable, migrated, and test-passing. Direct unreviewed commits by worker agents are prohibited.
  - Task branches: `feat/<task-id>-<slug>`, `fix/<issue-id>-<slug>`, `chore/<task-id>-<slug>`.
- **Parallelism Rule:** Activate only specialists required for the active phase. Only tasks with **disjoint file ownership** and satisfied dependencies run in parallel, each in its own `Workspace="branch"` (or git worktree via `"share"`). `backend-engineer` is the sole Alembic migration author across phases to avoid divergent migration heads.
- **Merge Checkpoints:** Rebase/merge onto `main` only after `pytest` + `alembic` migration/drift check + frontend `tsc`/`vite build` + `qa-engineer` `STEP G` sign-off.

---

## 5. Proposed Repository & Modular Monolith Folder Structure

```text
CareerPilot-AI/
├── .github/
│   └── workflows/
│       ├── ci.yml                     # Lint, typecheck, pytest, vite build
│       └── scheduled-discovery.yml    # GitHub Actions 30-min discovery cron mode
├── docs/
│   ├── MASTER_SPEC.md
│   ├── ORCHESTRATOR_INSTRUCTIONS.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── API_DESIGN.md
│   ├── API_DOCUMENTATION.md
│   ├── SOURCE_INTEGRATION_GUIDE.md
│   ├── AI_MATCHING_DESIGN.md
│   ├── APPLICATION_AUTOMATION.md
│   ├── DEPLOYMENT.md
│   ├── DEPLOYMENT_STATUS.md
│   ├── SECURITY.md
│   ├── TESTING.md
│   ├── TEST_REPORT.md
│   ├── TASK_BOARD.md
│   ├── IMPLEMENTATION_STATUS.md
│   ├── CURRENT_PHASE.md
│   ├── DECISIONS.md
│   └── DEFECT_LOG.md
├── infra/
│   ├── docker-compose.yml             # Default local DB: pinned postgres:18-alpine (volume /var/lib/postgresql)
│   └── seeds/
│       └── companies.yaml             # Declarative 100–150 target company registry
├── backend/
│   ├── .python-version                # Pinned 3.11.3
│   ├── pyproject.toml                 # Python 3.11+, FastAPI, SQLAlchemy 2, psycopg[binary], Alembic, Pytest; optional [ai] extras
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py                    # FastAPI app factory, lifespan, CORS, router registration
│   │   ├── core/                      # Module 1/13: Config, DB session/transactions, single-user security, logging, exceptions, scheduler
│   │   └── modules/                   # Modules 2–13/13:
│   │       ├── candidate/             # Profile, education, skills, projects, experience, certs, achievements, preferences
│   │       ├── companies/             # Company registry & metadata
│   │       ├── sources/               # BaseSourceAdapter, Greenhouse, Lever, Ashby, Workday, CareerPage, AlertIngest
│   │       ├── discovery/             # Async discovery engine, queue, rate limits, backoff, source_runs, health
│   │       ├── jobs/                  # Normalized jobs, locations, skills, dates, dedup, expiration, history
│   │       ├── eligibility/           # Deterministic pre-AI eligibility engine (ELIGIBLE / REVIEW_REQUIRED / INELIGIBLE)
│   │       ├── matching/              # 7-weight scoring engine, ppo/ subpackage, AI providers (Ollama/Gemini/ST/Fallback)
│   │       ├── resume/                # Resume parser (PDF/DOCX), ATS keyword analyzer, tailored DOCX/PDF generator
│   │       ├── applications/          # Strategy engine, Playwright form preparer, strict human approval state machine, tracker
│   │       ├── notifications/         # Dashboard notifications & optional authorized email provider
│   │       ├── analytics/             # DB-derived recruitment & source reliability metrics
│   │       └── audit/                 # Audit logs, automation runs, error tracking
│   └── tests/
│       ├── conftest.py                # Enforces TEST_DATABASE_URL (*_test) & blocks outbound network/submissions
│       ├── unit/
│       ├── integration/
│       └── contracts/
├── frontend/
│   ├── package.json                   # Pinned React 18 (^18.3), Vite, TS, Tailwind, Shadcn UI, TanStack Query, Zustand, DOMPurify
│   ├── vercel.json                    # SPA fallback rewrites for Vercel Hobby
│   ├── tsconfig.json
│   ├── vite.config.ts                 # /api proxy to localhost:8000
│   ├── index.html
│   ├── src/
│   │   ├── app/                       # Router (11 nav views + /profile + /calendar + 404), ErrorBoundary, providers
│   │   ├── components/                # Calm Tech UI primitives & shared layout (Sidebar, Header w/ Notification slot, StatusBadges)
│   │   ├── lib/                       # Typed API client, DOMPurify & URL-scheme sanitizer, formatters
│   │   ├── stores/                    # Zustand UI state (filters, 2–4 job comparison tray)
│   │   └── pages/                     # 11 nav pages + Candidate Profile + Jan–Apr 2027 Opportunity Calendar
│   └── tests/
│       ├── unit/                      # Vitest + Testing Library
│       └── e2e/                       # Playwright UI & safety workflow tests (Phase 4–6)
├── .env.example
├── .gitignore
├── scripts/
│   └── dev.ps1                        # PowerShell helpers invoking `uv run` (avoids WindowsApps python stub)
└── README.md
```

---

## 6. Database Entity Relationship Design (PostgreSQL 18 + SQLAlchemy 2.0)

All **43 tables** (`42` base entities from `MASTER_SPEC.md` §20 + normalized `candidate_achievements` per `ADR-007`, implemented incrementally per phase via Alembic migrations `0001`–`0006` while locked as a blueprint in `docs/DATABASE_SCHEMA.md`) use:
- `UUID` primary keys (`gen_random_uuid()` / Python `uuid4`).
- `TIMESTAMPTZ` UTC timestamps (`created_at`, plus `updated_at` on mutable tables only; append-only event/audit tables omit `updated_at`).
- Explicit foreign keys (`ON DELETE CASCADE` for child attributes, `ON DELETE RESTRICT` for `companies -> jobs`, `jobs -> applications`, `user_approvals -> applications`, and audit/application history), unique constraints for deduplication, and `deleted_at` soft-delete on mutable catalog entities (`companies`, `jobs`, `resumes`, `recruiter_contacts`).

### 6.1 Domain Entity Groups (43 Locked Tables — Mapping to `MASTER_SPEC.md` §13 & §20)

1. **Candidate Domain (9 tables)** — all carry `origin` (`SYSTEM_SEEDED`|`USER_ENTERED`|`RESUME_EXTRACTED`|`AI_SUGGESTED`), `is_verified`, and `verified_at`:
   - `candidate_profiles` (`github_url`, `portfolio_url`, `linkedin_url`, `origin`, `is_verified`) (1) ──1 `candidate_preferences` (`UNIQUE (candidate_id)`, `origin`, `is_verified`)
   - `candidate_profiles` (1) ──< `candidate_availability` (exams, Jan–Apr 2027 start/continuation window, `origin`, `is_verified`)
   - `candidate_profiles` (1) ──< `candidate_skills` (`skill_name`, `normalized_name`, `proficiency`, `origin`, `is_verified`, `verified_at`, `source_resume_id`)
   - `candidate_profiles` (1) ──< `candidate_projects` (`title`, `tech_stack`, `description`, `repo_url`, `live_url`, `origin`, `is_verified`, `verified_at`, `source_resume_id`)
   - `candidate_profiles` (1) ──< `candidate_education` (`degree`, `institution`, `batch_label`, `graduation_date`, `cgpa`, `origin`, `is_verified`, `verified_at`, `source_resume_id`)
   - `candidate_profiles` (1) ──< `candidate_experience` (`origin`, `is_verified`, `verified_at`, `source_resume_id`)
   - `candidate_profiles` (1) ──< `candidate_certifications` (`origin`, `is_verified`, `verified_at`, `source_resume_id`)
   - `candidate_profiles` (1) ──< `candidate_achievements` (`title`, `category`, `issuer`, `achieved_date`, `url`, `origin`, `is_verified`, `verified_at`, `source_resume_id`; normalized per `ADR-007`)

2. **Companies & Sources Domain (5 tables)**
   - `job_sources`: global source/provider catalog (`provider_key` [`greenhouse`/`lever`/`ashby`/`workday`/`career_page`/`alert_ingest`/`manual_url`], global rate-limit/adapter defaults).
   - `companies` (1) ──< `company_sources` >── (1) `job_sources` (`board_id`, `careers_url`, `frequency_minutes`, `is_enabled`, `integration_status`).
   - `company_sources` (1) ──< `source_runs` (`started_at`, `ended_at`, `retrieved_count`, `new_count`, `updated_count`, `duplicate_count`, `failure_count`, `error_details`).
   - `company_sources` (1) ──1 `source_health` (`UNIQUE (company_source_id)`, `consecutive_failures`, `last_success_at`, `next_retry_at`, `circuit_state`).

3. **Jobs & Intelligence Domain (9 tables)**
   - `companies` (1) ──< `jobs` (`job_source_id` FK, nullable `company_source_id` FK; partial unique index `(company_source_id, external_job_id) WHERE external_job_id IS NOT NULL AND deleted_at IS NULL` + partial unique index on `canonical_url_hash WHERE canonical_url_hash IS NOT NULL AND deleted_at IS NULL`; `duplicate_of_job_id`, `dedup_status` [`PRIMARY`/`POSSIBLE_DUPLICATE`/`DUPLICATE`]; `employment_type`, `ppo_status` [`CONFIRMED`/`POSSIBLE`/`UNKNOWN`], `ppo_tier` [`GUARANTEED_PPO`/`PERFORMANCE_BASED_PPO`/`POSSIBLE_CONVERSION`/`NONE`], `ppo_evidence_type`, `ppo_evidence_url`, `ppo_excerpt`, `ppo_confidence`, `ppo_verified_at`, `current_status` [`ACTIVE`/`EXPIRED`/`CLOSED`], `first_discovered_at`, `last_verified_at`, `deleted_at`).
   - `jobs` (1) ──< `job_locations` (`city`, `state`, `country`, `workplace_type` [`REMOTE`/`HYBRID`/`ONSITE`/`UNSPECIFIED`])
   - `jobs` (1) ──< `job_skills` (`skill_name`, `normalized_name`, `requirement_type` [`REQUIRED`/`PREFERRED`])
   - `jobs` (1) ──1 `job_dates` (`UNIQUE (job_id)`, `published_at`, `deadline_at`, `expected_start_date`, `internship_duration_months`)
   - `jobs` (1) ──1 `job_compensation` (`UNIQUE (job_id)`, `stipend_min`, `stipend_max`, `salary_min`, `salary_max`, `currency`, `period`)
   - `jobs` (1) ──< `job_benefits`
   - `jobs` (1) ──< `job_links` (`link_type` [`APPLICATION`/`ORIGINAL`/`REFERRAL`/`CAREERS`], `url`)
   - `jobs` (1) ──< `job_history` (append-only field-level status/change audit)
   - `jobs` (1) ──< `job_matches` >── (1) `candidate_profiles` (`UNIQUE (candidate_id, job_id)`, `is_saved`, `saved_at`, `eligibility_status` [`ELIGIBLE`/`REVIEW_REQUIRED`/`INELIGIBLE`], `eligibility_reasons` JSONB, `total_score`, `match_category`, 7 sub-scores, `missing_skills` JSONB, `explanation` JSONB, `confidence`, `scored_at`)

4. **Resume Domain (6 tables)**
   - `candidate_profiles` (1) ──< `resumes` (`is_master`, partial unique index `UNIQUE (candidate_id) WHERE is_master = TRUE AND archived_at IS NULL AND deleted_at IS NULL`, `version_label`, `file_path`, `file_hash`, `mime_type`, `parse_status`, `archived_at`, `deleted_at`)
   - `resumes` (1) ──< `resume_sections`
   - `resumes` (1) ──< `resume_skills`
   - `resumes` (1) ──< `resume_analyses` >── (0..1) `jobs` (`ats_keywords`, `missing_keywords`, `recommendations`)
   - `resumes` (1) ──< `resume_job_mappings` >── (1) `jobs`
   - `resumes` (1) ──< `generated_documents` >── (0..1) `jobs` (`doc_type` [`RESUME_DOCX`/`RESUME_PDF`/`COVER_LETTER_DOCX`/`COVER_LETTER_PDF`], `file_path`, `factual_verification_passed`)

5. **Applications & Approval Gate Domain (8 tables)**
   - `applications` (`candidate_id`, `job_id`, **UNIQUE `(candidate_id, job_id)`** to prevent duplicate applications at DB level; `state` [`DRAFT`/`PREPARING`/`READY_FOR_REVIEW`/`AWAITING_APPROVAL`/`APPROVED`/`SUBMITTED`/`CONFIRMATION_RECORDED`/`NEEDS_REVISION`/`FAILED`/`EXPIRED`/`WITHDRAWN`], `tracker_stage` [`DISCOVERED`/`SHORTLISTED`/`RESUME_PREPARED`/`AWAITING_APPROVAL`/`APPLIED`/`ASSESSMENT_RECEIVED`/`INTERVIEW_SCHEDULED`/`REJECTED`/`SELECTED`/`WITHDRAWN`], `current_approval_id` FK → `user_approvals.id` `ON DELETE RESTRICT` + DB `CHECK (state NOT IN ('APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED') OR current_approval_id IS NOT NULL)`, `application_method`, `confirmation_reference`, `submitted_at`)
   - `applications` (1) ──< `application_answers` (`question_text`, `answer_text`, `is_verified`)
   - `applications` (1) ──< `application_documents` >── `generated_documents` / `resumes`
   - `applications` (1) ──< `application_checklists`
   - `applications` (1) ──< `application_events` (append-only immutable timeline of every state & tracker transition)
   - `applications` (1) ──< `user_approvals` (append-only immutable approval records: `approved_by`, `approved_at`, `snapshot_hash`, `decision`, `notes`)
   - `recruiter_contacts` (`company_id` FK nullable, `application_id` FK nullable, `CHECK (company_id IS NOT NULL OR application_id IS NOT NULL)`, `deleted_at`; public/user-entered only, never fabricated)
   - `applications` (1) ──< `follow_ups`

6. **Automation, Audit & Settings Domain (6 tables)**
   - `ai_analysis_runs` (`provider`, `model`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `status`, `error_message`)
   - `automation_runs` (`run_type`, `started_at`, `ended_at`, `status`, `summary` JSONB; plus unique partial index on `run_type WHERE status = 'RUNNING'` + PG advisory lock to prevent overlapping discovery runs)
   - `automation_errors` (`run_id`, `module`, `severity`, `message`, `context` JSONB)
   - `audit_logs` (append-only: `actor`, `action`, `entity_type`, `entity_id`, `before_state` JSONB, `after_state` JSONB, `created_at`)
   - `notifications` (`category`, `severity`, `title`, `body`, `entity_ref`, `is_read`, `created_at`)
   - `system_settings` (`key`, `value` JSONB, `updated_at`) — scoring weights, location filters, scheduler cadence, AI provider mode & external-AI consent flags.

---

## 7. API Module Design (`/api/v1`)

All routes use versioned `/api/v1` prefix, Pydantic v2 schemas, a single canonical `PaginatedResponse<T>` envelope (`items`, `total`, `page`, `page_size`, `total_pages`), a single RFC 7807 sanitized error envelope (`type`, `title`, `status`, `detail`, `errors`, `request_id`), single-user API authorization guard (`core/security.py`, protecting private candidate/document/approval routes), and strict separation between HTTP routers (`router.py`) and domain services (`service.py`).

| Module Prefix | Core Endpoints | Key Responsibilities |
| :--- | :--- | :--- |
| `/api/v1/health` | `GET /health`, `GET /health/ready` | Liveness, PostgreSQL 18 connectivity (`503` when unreachable), scheduler & AI provider readiness |
| `/api/v1/auth` | `POST /auth/login`, `POST /auth/logout`, `GET /auth/session` | Single-user local/hosted API token or HTTP-only session verification |
| `/api/v1/candidate` | `GET/PUT /profile`, CRUD `/education`, `/skills`, `/projects`, `/experience`, `/certifications`, `/achievements`, `/preferences`, `/availability`, `POST .../verify`, `POST /profile/import-resume/{resume_id}` | Editable master profile; explicit verification gate for extracted fields |
| `/api/v1/companies` | `GET/POST /companies`, `GET/PATCH /companies/{id}`, `POST /companies/import` | Registry CRUD + YAML/CSV seed import for 100–150+ companies |
| `/api/v1/sources` | `GET/POST /sources`, `PATCH /sources/{id}`, `GET /sources/health`, `POST /sources/{id}/check` | ATS source configs, enable/frequency updates, health status & probes |
| `/api/v1/discovery` | `POST /discovery/run`, `GET /discovery/status`, `GET /discovery/runs`, `GET /discovery/runs/{id}`, `POST /discovery/ingest-url`, `POST /discovery/ingest-alert` | Trigger discovery cycle, lock status, run metrics, manual URL & alert ingestion |
| `/api/v1/jobs` | `GET /jobs` (search/multi-facet filters/sort/paginate + embedded `company`, `match_summary`, `ppo_status`), `GET /jobs/{id}`, `GET /jobs/{id}/history`, `POST /jobs/compare`, `PATCH /jobs/{id}/save`, `PATCH /jobs/{id}/shortlist` | Normalized job catalog, comparison view (2–4 jobs), history, save/shortlist |
| `/api/v1/calendar` | `GET /calendar/opportunities` | Aggregates Jan–Apr 2027 start windows, deadlines, exam blackouts & follow-ups |
| `/api/v1/eligibility` & `/matching` | `POST /eligibility/evaluate`, `GET /jobs/{id}/eligibility`, `POST /matching/evaluate`, `GET /jobs/{id}/match`, `GET /jobs/{id}/ppo`, `POST /jobs/{id}/ppo/analyze` | Deterministic eligibility gate, 7-weight scoring & PPO evidence inspection |
| `/api/v1/resumes` | `POST /resumes/upload`, `GET /resumes`, `GET /resumes/{id}`, `POST /resumes/{id}/set-master`, `DELETE /resumes/{id}`, `POST /resumes/{id}/analyze`, `POST /resumes/generate`, `GET /resumes/documents`, `GET /resumes/documents/{id}/download` | Master resume preservation, ATS gap analysis, factual DOCX/PDF generation & authenticated download |
| `/api/v1/applications` | `POST /applications`, `GET /applications`, `GET /applications/{id}/strategy`, `GET/PUT /applications/{id}/answers`, `GET/PATCH /applications/{id}/checklist`, `POST /applications/{id}/prepare`, `POST /applications/{id}/request-approval`, `POST /applications/{id}/approve`, `POST /applications/{id}/request-revision`, `POST /applications/{id}/withdraw`, `PATCH /applications/{id}/confirmation`, `PATCH /applications/{id}/stage`, `GET /applications/{id}/timeline`, CRUD `/contacts` & `/follow-ups`, `GET /follow-ups/upcoming` | Strategy selection, Playwright draft prep, **hard approval guard**, confirmation capture, tracking & follow-ups |
| `/api/v1/analytics` | `GET /analytics/overview`, `/sources`, `/locations`, `/categories`, `/ppo`, `/match-distribution`, `/funnel`, `/resumes`, `/skills` | Real DB-derived metrics & trends (zero fabricated numbers) |
| `/api/v1/notifications` | `GET /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/mark-all-read` | Match, PPO, deadline, approval, and source-failure alerts |
| `/api/v1/settings` | `GET/PUT /settings` | Canonical config for scoring weights, target cities, scheduler interval, AI mode & consent |
| `/api/v1/audit` | `GET /audit/logs`, `GET /audit/errors`, `GET /audit/ai-runs`, `GET /audit/automation-runs` | Compliance, approval trail, quota usage & automation errors |

---

## 8. Phased Implementation Plan (Phase 0 – Phase 6)

- **Phase 0 — Foundation, Repository, DB & Config:** Git init + baseline commit (`main`), tooling (`uv`/Python 3.11.3 + Node 22 + React 18), FastAPI core skeleton, React Calm Tech shell (`/profile`, `/calendar`, 11 nav views, Notification slot), Docker Compose pinned `postgres:18-alpine` (local PG 18 fallback), Alembic core baseline (`0001_initial_core_schema.py`), CI workflow, config/env validation, health checks, core docs.
- **Phase 1 — Candidate Profile & Resume Ingestion:** Alembic `0002`+`0003` (9 candidate + 6 resume = 15 tables), Candidate CRUD + `origin` provenance & explicit verification workflow, hardened PDF/DOCX upload & extraction, explicit master resume designation, Candidate Profile UI.
- **Phase 2 — Company Registry, Sources & Discovery Engine:** Alembic `0004` (companies/sources/jobs tables), 100–150 company YAML seed, `BaseSourceAdapter`, Greenhouse/Lever/Ashby/career-page/alert adapters, normalization, deduplication & expiration tracking, APScheduler + GitHub Actions mode.
- **Phase 3 — Eligibility, AI Matching & PPO Intelligence:** Alembic `0005` (`job_matches`, `ai_analysis_runs`), deterministic eligibility gate, 7-dimension configurable scoring (exact + synonym + Sentence Transformers + Ollama/Gemini optional + deterministic fallback), PPO evidence classifier (`CONFIRMED`/`POSSIBLE`/`UNKNOWN` + citation).
- **Phase 4 — Resume Studio & Application Preparation:** Alembic `0006` (applications/approvals/contacts/follow-ups), ATS keyword gap analyzer, factual DOCX/PDF generator, Application Strategy Engine, Playwright form preparer, **mandatory Human Approval state machine**, Playwright E2E harness.
- **Phase 5 — Frontend Dashboard & Analytics:** Complete Calm Tech 11-view React dashboard, DOMPurify HTML/URL sanitization, Overview metrics, Discover/Recommended/PPO views, Job comparison, Jan–Apr 2027 Opportunity Calendar, Application Center & Tracker, Skill Gap & DB-driven Analytics.
- **Phase 6 — Scheduling, Notifications, Hardening & Deployment:** Dashboard + opt-in email notifications, security hardening audit, full Playwright E2E regression suite, Supabase Free + Vercel Hobby + Local deployment verification & final acceptance report.

---

## 9. External Dependencies, Free-Tier Limits & Mitigations

| Dependency | Role | Free-Tier / Local Constraint | Mitigation |
| :--- | :--- | :--- | :--- |
| **PostgreSQL 18 (Docker Default / Local Fallback / Supabase Free)** | Primary relational store | Supabase Free: 500 MB DB storage, 1 GB file storage, pauses after 7 days inactivity; direct DB host is IPv6-only; Supavisor `:6543` disables prepared statements | Local `postgres:18-alpine` Docker default (port `5433:5432`) + local PG 18 fallback; Supavisor IPv4 pooler (`statement_cache_size=0` / session `:5432` for Alembic); unified `DATABASE_URL` SSL normalization; prune raw HTML & old logs. |
| **Ollama (Local LLM)** | Local NLP, extraction, cover letter drafting | Requires local RAM/CPU/GPU; not detected on `PATH` yet | All critical pipelines (eligibility, skill matching, keyword scoring, template resumes) work deterministically without Ollama; async background timeouts prevent UI blocking. |
| **Sentence Transformers** | Local semantic similarity (`all-MiniLM-L6-v2` ~90 MB) | Pulls heavy `torch` wheels; CPU inference latency | Keep in optional `[project.optional-dependencies] ai`; cache embeddings in JSONB/disk and compare in-memory (no `pgvector`); deterministic fallback if absent. |
| **Google Gemini API (Optional)** | Optional cloud reasoning | Free tier RPM/RPD limits & external data transmission risk | Disabled by default; explicit opt-in & per-feature consent; token/request caps tracked in `ai_analysis_runs`; never send private docs unconsented. |
| **Vercel Hobby** | Frontend hosting (optional) | Static SPA cannot reach `http://localhost` from remote devices; Chrome PNA blocks `https://` → `localhost` without PNA headers | Primary zero-cost runtime is local Vite + local FastAPI; Vercel Hobby requires an HTTPS-tunneled/hosted backend + enabled single-user auth + `vercel.json` SPA rewrites. |
| **GitHub Actions** | CI + optional low-frequency discovery | 2,000 mins/mo on private repos; 30-min cron (`1,440` runs/mo) would exhaust quota; cannot reach local Docker DB | CI on `ubuntu-latest` (`< 3 min` target, Playwright deferred to Phase 4+); local `APScheduler` is primary 30-min runner; GHA discovery cron is manual/low-frequency (e.g., every 4h) targeting Supabase + DB advisory locks. |
| **Playwright** | Permitted form prep & E2E tests | High RAM; `uvicorn --reload` Windows event-loop conflict | Run Playwright prep in dedicated worker/thread in Phase 4+; explicit user trigger only; immediate handoff on CAPTCHA/auth walls. |

---

## 10. Technical Risks & Mitigations

1. **Python PATH Shadowing on Windows (`WindowsApps\python.exe`)**: Running bare `python` fails inside shells. **Mitigation:** Pin `.python-version` (`3.11.3`), use `uv run` in `scripts/dev.ps1` and CI, and use `psycopg[binary]` (v3) to avoid MSVC build issues.
2. **Docker PG 18 Volume & Port Collisions**: PG 18 Docker changed volume layout to `/var/lib/postgresql` and local Windows PG 18 may occupy `5432`. **Mitigation:** Mount `/var/lib/postgresql` and default Docker host port to `${POSTGRES_PORT:-5433}:5432`; enforce `TEST_DATABASE_URL` (`*_test`) isolation.
3. **Prompt Injection & XSS in Untrusted Job Descriptions**: Scraped postings could embed scripts/instructions. **Mitigation:** Treat external text as untrusted data; backend BS4/bleach sanitization + frontend **DOMPurify** + `https?://` link validation + `rel="noopener noreferrer"`; isolate LLM delimiters.
4. **Accidental / Unapproved Job Submission**: Automation bug submitting an application. **Mitigation:** Playwright preparer has **no automated submit path**; DB `CHECK` constraint + FK `applications.current_approval_id -> user_approvals.id` prevents reaching `APPROVED`/`SUBMITTED` without an immutable approval row.
5. **ATS Drift / Rate Limiting / Duplicate False Positives**: **Mitigation:** `BaseSourceAdapter`, per-domain rate limiter, exponential backoff, `source_health` circuit breaker, partial unique indexes (`(company_source_id, external_job_id)` and `canonical_url_hash`), and `possible_duplicate` flagging without blind merges.

---

## 11. Clarifications Needed Before / During Phase 1

1. **Candidate Details & Master Resume (Phase 1):** Full name, contact email, phone, current city, GitHub/LinkedIn/Portfolio URLs, CGPA/percentage, Jan–Apr 2027 exam constraints, and master resume PDF/DOCX.
2. **Ollama & Gemini Preference (Phase 3):** Whether you plan to install Ollama locally (and available RAM) and whether optional Gemini API integration should be enabled.
3. **Target Company Seed Preferences (Phase 2):** Any priority Indian companies/domains for the initial 100–150 company registry.
4. **GitHub Remote Repository:** Remote URL when ready to push branches and run GitHub Actions.
