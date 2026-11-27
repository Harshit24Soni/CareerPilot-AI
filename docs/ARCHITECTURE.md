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
| PostgreSQL CLI | `psql.exe` (PostgreSQL 18 at `C:\Program Files\PostgreSQL\18\bin\psql.exe`) | Local Postgres CLI present; service status & credentials unverified. |
| Docker | `docker.exe` (`DockerDesktop`) | Available for containerized local PostgreSQL 16/18 + reproducible dev. |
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
| `docs/DATABASE_SCHEMA.md`, `docs/API_DESIGN.md`, `docs/API_DOCUMENTATION.md` | `software-architect` | `backend-engineer`, `frontend-engineer`, `ai-engineer`, `discovery-engineer` | **Locked after sign-off** |
| `docs/TEST_REPORT.md`, `docs/DEFECT_LOG.md`, `docs/TESTING.md` | `qa-engineer` | Coordinator | **QA-managed** |
| `docs/SECURITY.md` | `security-reviewer` | Coordinator | **Security-managed** |
| `docs/DEPLOYMENT.md`, `docs/DEPLOYMENT_STATUS.md`, `.github/workflows/*`, `docker-compose.yml`, `Dockerfile*`, `.env.example` | `devops-engineer` | `backend-engineer`, `frontend-engineer`, `security-reviewer` | Per-task |
| `backend/app/core/*`, `backend/app/main.py`, `backend/pyproject.toml`, `backend/alembic/*` | `backend-engineer` | `software-architect`, `security-reviewer` | Per-task |
| `backend/app/modules/{candidate,companies,jobs,applications,notifications,analytics,audit}/*` | `backend-engineer` | `software-architect` | Per-task |
| `backend/app/modules/{sources,discovery}/*` | `discovery-engineer` | `backend-engineer`, `software-architect` | Per-task |
| `backend/app/modules/{matching,eligibility,resume}/*` + PPO analyzer | `ai-engineer` | `backend-engineer`, `software-architect` | Per-task |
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
2. **E–F (Build & Self-Test):** Implement in isolated workspace (`branch` / `share`); run local automated tests.
3. **G–H (Independent Verification):** `qa-engineer` runs independent tests (`inherit` or merged candidate branch); `security-reviewer` audits sensitive changes.
4. **I–J (Defect Loop):** Log failures in `docs/DEFECT_LOG.md`; **maximum 3 automatic fix rounds** before escalating to the Human Owner.
5. **K (Integrate):** Orchestrator inspects diff + actual test outputs, updates `TASK_BOARD.md` & `IMPLEMENTATION_STATUS.md`, and merges to `main`.

### 4.3 Git & Integration Strategy
- **Initialization (`P0-01`):** Initialize Git with default branch `main`. Never commit secrets (`.env`, local resumes, DB dumps, `.venv`, `node_modules`).
- **Branching:**
  - `main`: Always buildable, migrated, and test-passing. Direct unreviewed commits by worker agents are prohibited.
  - Task branches: `feat/<task-id>-<slug>`, `fix/<issue-id>-<slug>`, `chore/<task-id>-<slug>`.
- **Parallelism Rule:** Only tasks with **disjoint file ownership** and satisfied dependencies run in parallel, each in its own `Workspace="branch"` (or git worktree via `"share"`).
- **Merge Checkpoints:** Rebase/merge onto `main` only after `pytest` + `alembic` migration check + frontend `tsc`/`vite build` + `qa-engineer` sign-off.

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
│   ├── docker-compose.yml             # Local PostgreSQL 16/18 + pgvector/extensions if needed
│   └── seeds/
│       └── companies.yaml             # Declarative 100–150 target company registry
├── backend/
│   ├── pyproject.toml                 # Python 3.11+, FastAPI, SQLAlchemy 2, Alembic, Pytest, etc.
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py                    # FastAPI app factory, lifespan, router registration
│   │   ├── core/                      # Config, DB session/transactions, security, logging, exceptions, scheduler
│   │   └── modules/
│   │       ├── candidate/             # Profile, education, skills, projects, experience, certs, preferences
│   │       ├── companies/             # Company registry & metadata
│   │       ├── sources/               # BaseSourceAdapter, Greenhouse, Lever, Ashby, Workday, CareerPage, AlertIngest
│   │       ├── discovery/             # Async discovery engine, queue, rate limits, backoff, source_runs, health
│   │       ├── jobs/                  # Normalized jobs, locations, skills, dates, dedup, expiration, history
│   │       ├── eligibility/           # Deterministic pre-AI eligibility engine (ELIGIBLE / REVIEW_REQUIRED / INELIGIBLE)
│   │       ├── matching/              # 7-weight scoring engine, PPO intelligence analyzer, AI providers (Ollama/Gemini/ST/Fallback)
│   │       ├── resume/                # Resume parser (PDF/DOCX), ATS keyword analyzer, tailored DOCX/PDF generator
│   │       ├── applications/          # Strategy engine, Playwright form preparer, strict human approval state machine, tracker
│   │       ├── notifications/         # Dashboard notifications & optional authorized email provider
│   │       ├── analytics/             # DB-derived recruitment & source reliability metrics
│   │       └── audit/                 # Audit logs, automation runs, error tracking
│   └── tests/
│       ├── conftest.py
│       ├── unit/
│       ├── integration/
│       └── contracts/
├── frontend/
│   ├── package.json                   # React 18, Vite, TS, Tailwind, Shadcn UI, TanStack Query, Zustand, React Router
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── src/
│   │   ├── app/                       # Router, providers (QueryClient, Theme, Toast)
│   │   ├── components/                # Calm Tech UI primitives & shared layout (Sidebar, Header, StatusBadges)
│   │   ├── lib/                       # Typed API client, formatters, constants
│   │   ├── stores/                    # Zustand UI state (filters, comparison drawer)
│   │   └── pages/                     # 11 nav pages + Jan–Apr 2027 Opportunity Calendar
│   └── tests/
│       └── e2e/                       # Playwright UI & safety workflow tests
├── .env.example
├── .gitignore
├── Makefile / scripts/                # Cross-platform PowerShell/make dev helpers
└── README.md
```

---

## 6. Database Entity Relationship Design (PostgreSQL + SQLAlchemy 2.0)

All tables use:
- `UUID` primary keys (`gen_random_uuid()` / Python `uuid4`).
- `TIMESTAMPTZ` UTC timestamps (`created_at`, `updated_at`).
- Explicit foreign keys (`ON DELETE CASCADE` for child attributes, `RESTRICT` for audit/application history), unique constraints for deduplication, and `deleted_at` soft-delete where specified.

### 6.1 Domain Entity Groups (Mapping 1:1 to `MASTER_SPEC.md` §20)

1. **Candidate Domain**
   - `candidate_profiles` (1) ──< `candidate_preferences` (1:1 or 1:N)
   - `candidate_profiles` (1) ──< `candidate_availability` (exams, Jan–Apr 2027 start/continuation window)
   - `candidate_profiles` (1) ──< `candidate_skills` (`skill_name`, `normalized_name`, `proficiency`, `is_verified`)
   - `candidate_profiles` (1) ──< `candidate_projects` (`title`, `tech_stack`, `description`, `url`, `is_verified`)
   - `candidate_profiles` (1) ──< `candidate_education` (`degree`, `university`, `batch`, `graduation_date`, `cgpa`, `is_verified`)
   - `candidate_profiles` (1) ──< `candidate_experience` (`is_verified`)
   - `candidate_profiles` (1) ──< `candidate_certifications` (`is_verified`)

2. **Companies & Sources Domain**
   - `companies` (1) ──< `company_sources` >── (1) `job_sources` (provider type: `greenhouse`, `lever`, `ashby`, `workday`, `career_page`, `alert_ingest`, `manual_url`; board ID, careers URL, frequency, enabled flag)
   - `company_sources` (1) ──< `source_runs` (`started_at`, `ended_at`, `retrieved_count`, `new_count`, `updated_count`, `duplicate_count`, `failure_count`, `error_details`)
   - `company_sources` (1) ──1 `source_health` (`consecutive_failures`, `last_success_at`, `next_retry_at`, `circuit_state`)

3. **Jobs & Intelligence Domain**
   - `companies` (1) ──< `jobs` (unique constraint on `(source_id, external_job_id)` where `external_job_id IS NOT NULL`, plus canonical fingerprint/URL uniqueness checks; `employment_type`, `ppo_status` [`CONFIRMED`/`POSSIBLE`/`UNKNOWN`], `ppo_evidence_type`, `ppo_evidence_url`, `ppo_excerpt`, `ppo_confidence`, `ppo_verified_at`, `current_status` [`ACTIVE`/`EXPIRED`/`CLOSED`], `first_discovered_at`, `last_verified_at`)
   - `jobs` (1) ──< `job_locations` (`city`, `state`, `country`, `workplace_type` [`REMOTE`/`HYBRID`/`ONSITE`/`UNSPECIFIED`])
   - `jobs` (1) ──< `job_skills` (`skill_name`, `normalized_name`, `requirement_type` [`REQUIRED`/`PREFERRED`])
   - `jobs` (1) ──1 `job_dates` (`published_at`, `deadline_at`, `expected_start_date`, `internship_duration_months`)
   - `jobs` (1) ──1 `job_compensation` (`stipend_min`, `stipend_max`, `salary_min`, `salary_max`, `currency`, `period`)
   - `jobs` (1) ──< `job_benefits`
   - `jobs` (1) ──< `job_links` (`link_type` [`APPLICATION`/`ORIGINAL`/`REFERRAL`/`CAREERS`], `url`)
   - `jobs` (1) ──< `job_history` (field-level status/change audit)
   - `jobs` (1) ──< `job_matches` >── (1) `candidate_profiles` (`eligibility_status` [`ELIGIBLE`/`REVIEW_REQUIRED`/`INELIGIBLE`], `eligibility_reasons` JSONB, `total_score`, `match_category`, 7 sub-scores, `missing_skills` JSONB, `explanation` JSONB, `confidence`, `scored_at`)

4. **Resume Domain**
   - `candidate_profiles` (1) ──< `resumes` (`is_master`, `version_label`, `file_path`, `file_hash`, `mime_type`, `parse_status`, `archived_at`)
   - `resumes` (1) ──< `resume_sections`
   - `resumes` (1) ──< `resume_skills`
   - `resumes` (1) ──< `resume_analyses` >── (0..1) `jobs` (`ats_keywords`, `missing_keywords`, `recommendations`)
   - `resumes` (1) ──< `resume_job_mappings` >── (1) `jobs`
   - `resumes` (1) ──< `generated_documents` >── (0..1) `jobs` (`doc_type` [`RESUME_DOCX`/`RESUME_PDF`/`COVER_LETTER_DOCX`/`COVER_LETTER_PDF`], `file_path`, `factual_verification_passed`)

5. **Applications & Approval Gate Domain**
   - `applications` (`candidate_id`, `job_id`, **UNIQUE `(candidate_id, job_id)`** to prevent duplicate applications at DB level; `state` [`DRAFT`/`PREPARING`/`READY_FOR_REVIEW`/`AWAITING_APPROVAL`/`APPROVED`/`SUBMITTED`/`CONFIRMATION_RECORDED`/`NEEDS_REVISION`/`FAILED`/`EXPIRED`/`WITHDRAWN`], `tracker_stage` [`DISCOVERED`/`SHORTLISTED`/`RESUME_PREPARED`/`AWAITING_APPROVAL`/`APPLIED`/`ASSESSMENT_RECEIVED`/`INTERVIEW_SCHEDULED`/`REJECTED`/`SELECTED`/`WITHDRAWN`], `application_method`, `confirmation_reference`, `submitted_at`)
   - `applications` (1) ──< `application_answers` (`question_text`, `answer_text`, `is_verified`)
   - `applications` (1) ──< `application_documents` >── `generated_documents` / `resumes`
   - `applications` (1) ──< `application_checklists`
   - `applications` (1) ──< `application_events` (immutable timeline of every state & tracker transition)
   - `applications` (1) ──< `user_approvals` (**mandatory foreign-key record** required before transitioning `AWAITING_APPROVAL -> APPROVED -> SUBMITTED`: `approved_by`, `approved_at`, `snapshot_hash`, `decision`, `notes`)
   - `companies` / `applications` ──< `recruiter_contacts` (public/user-entered only, never fabricated)
   - `applications` (1) ──< `follow_ups`

6. **Automation, Audit & Settings Domain**
   - `ai_analysis_runs` (`provider`, `model`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `status`, `error_message`)
   - `automation_runs` (`run_type`, `started_at`, `ended_at`, `status`, `summary` JSONB)
   - `automation_errors` (`run_id`, `module`, `severity`, `message`, `context` JSONB)
   - `audit_logs` (`actor`, `action`, `entity_type`, `entity_id`, `before_state` JSONB, `after_state` JSONB, `created_at`)
   - `notifications` (`category`, `severity`, `title`, `body`, `entity_ref`, `is_read`, `created_at`)
   - `system_settings` (`key`, `value` JSONB, `updated_at`) — scoring weights, location filters, scheduler cadence, AI provider mode.

---

## 7. API Module Design (`/api/v1`)

All routes use versioned `/api/v1` prefix, Pydantic v2 request/response schemas, RFC 7807 / structured sanitized error envelopes, and strict separation between HTTP routers (`router.py`) and domain services (`service.py`).

| Module Prefix | Core Endpoints | Key Responsibilities |
| :--- | :--- | :--- |
| `/api/v1/health` | `GET /health`, `GET /health/ready` | Liveness, DB connectivity, scheduler & AI provider readiness |
| `/api/v1/candidate` | `GET/PUT /profile`, CRUD `/education`, `/skills`, `/projects`, `/experience`, `/certifications`, `/preferences`, `/availability`, `POST .../verify` | Editable master profile; explicit verification gate for extracted fields |
| `/api/v1/companies` | `GET/POST /companies`, `GET/PATCH /companies/{id}`, `POST /companies/import` | Registry CRUD + YAML/CSV seed import for 100–150+ companies |
| `/api/v1/sources` | `GET/POST /sources`, `GET /sources/health`, `POST /sources/{id}/check` | ATS source configs, health status, manual health probes |
| `/api/v1/discovery` | `POST /discovery/run`, `GET /discovery/runs`, `POST /discovery/ingest-url`, `POST /discovery/ingest-alert` | Trigger discovery cycle, inspect run metrics, manual URL & alert ingestion |
| `/api/v1/jobs` | `GET /jobs` (search/filter/sort/paginate), `GET /jobs/{id}`, `POST /jobs/compare`, `PATCH /jobs/{id}/save` | Normalized job catalog, Jan–Apr 2027 filter, comparison view, history |
| `/api/v1/matching` | `POST /matching/evaluate`, `GET /jobs/{id}/match`, `PUT /matching/weights` | Run eligibility + 7-weight scoring + PPO analysis; explainable breakdown |
| `/api/v1/resumes` | `POST /resumes/upload`, `GET /resumes`, `POST /resumes/{id}/analyze`, `POST /resumes/generate`, `GET /documents/{id}/download` | Master resume preservation, ATS gap analysis, factual DOCX/PDF generation |
| `/api/v1/applications` | `POST /applications`, `GET /applications`, `POST /applications/{id}/prepare`, `POST /applications/{id}/request-approval`, `POST /applications/{id}/approve`, `POST /applications/{id}/mark-submitted`, `PATCH /applications/{id}/stage`, `GET /applications/{id}/timeline` | Strategy selection, Playwright draft prep, **hard approval guard**, tracking & follow-ups |
| `/api/v1/analytics` | `GET /analytics/overview`, `/sources`, `/locations`, `/categories`, `/ppo`, `/funnel`, `/skills` | Real DB-derived metrics & trends (zero fabricated numbers) |
| `/api/v1/notifications` | `GET /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/mark-all-read` | Match, PPO, deadline, approval, and source-failure alerts |
| `/api/v1/settings` | `GET/PUT /settings` | Configurable scoring weights, target cities, scheduler interval, AI mode |
| `/api/v1/audit` | `GET /audit/logs`, `GET /audit/errors` | Compliance, approval trail, automation errors |

---

## 8. Phased Implementation Plan (Phase 0 – Phase 6)

- **Phase 0 — Foundation, Repository, DB & Config:** Git init, `.gitignore`, Python 3.11 (`uv`) + FastAPI skeleton, React 18 + Vite + Tailwind/Shadcn skeleton, Docker Compose PostgreSQL, SQLAlchemy 2.0 + Alembic baseline migration (all core schemas), CI workflow, config/env validation, health endpoint, core docs.
- **Phase 1 — Candidate Profile & Resume Ingestion:** Candidate profile CRUD + verification workflow, PDF/DOCX upload & extraction, master resume immutability, Candidate Profile UI.
- **Phase 2 — Company Registry, Sources & Discovery Engine:** 100–150 company YAML seed, `BaseSourceAdapter`, Greenhouse/Lever/Ashby adapters, rate-limited career page & user alert/URL ingestion, deduplication & expiration tracking, APScheduler + GitHub Actions mode.
- **Phase 3 — Eligibility, AI Matching & PPO Intelligence:** Deterministic eligibility gate, 7-dimension configurable scoring (exact + synonym + Sentence Transformers + Ollama/Gemini optional + deterministic fallback), PPO evidence classifier (`CONFIRMED`/`POSSIBLE`/`UNKNOWN` + citation).
- **Phase 4 — Resume Studio & Application Preparation:** ATS keyword gap analyzer, factual DOCX/PDF generator (ReportLab / python-docx), Application Strategy Engine, Playwright form inspector/preparer, **mandatory Human Approval state machine**.
- **Phase 5 — Frontend Dashboard & Analytics:** Calm Tech 11-view React dashboard, Overview metrics, Discover/Recommended/PPO views, Job comparison, Jan–Apr 2027 Opportunity Calendar, Application Center & Tracker, Skill Gap & DB-driven Analytics.
- **Phase 6 — Scheduling, Notifications, Hardening & Deployment:** Dashboard + opt-in email notifications, security hardening audit, Playwright E2E regression suite, Supabase Free + Vercel Hobby + Local deployment verification & final acceptance report.

---

## 9. External Dependencies, Free-Tier Limits & Mitigations

| Dependency | Role | Free-Tier / Local Constraint | Mitigation |
| :--- | :--- | :--- | :--- |
| **PostgreSQL (Local / Docker / Supabase Free)** | Primary relational store | Supabase Free: 500 MB DB storage, 1 GB file storage, pauses after 7 days inactivity; egress caps | Local Docker Postgres for dev/heavy runs; retention/archival policy on old `job_history` raw HTML; store only parsed text + compact artifacts. |
| **Ollama (Local LLM)** | Local NLP, extraction, cover letter drafting | Requires local RAM/CPU/GPU; not detected on `PATH` yet | All critical pipelines (eligibility, skill matching, keyword scoring, template resumes) work deterministically without Ollama; LLM is additive. |
| **Sentence Transformers** | Local semantic similarity (`all-MiniLM-L6-v2` ~90 MB) | CPU inference latency & initial model download (~90 MB) | Lazy-load & cache embeddings per job/profile hash; fallback to TF-IDF/exact+synonym matching if unavailable. |
| **Google Gemini API (Optional)** | Optional cloud reasoning | Free tier RPM/RPD limits & external data transmission risk | Disabled by default; requires explicit user opt-in & API key; never transmit private candidate docs without explicit per-feature consent; rate-limited token bucket. |
| **Vercel Hobby** | Frontend hosting | Non-commercial, 100 GB bandwidth, serverless function limits (unused if frontend-only SPA) | Host static Vite SPA on Vercel Hobby; backend runs locally or via self-hosted/GitHub Actions sync. |
| **GitHub Actions** | CI + optional discovery cron | 2,000 mins/mo on private repos (unlimited on public); cron triggers can lag 5–30+ mins | Keep CI lean (<3 min); discovery scheduler handles non-punctual triggers cleanly via `last_verified_at` and lock flags. |
| **Playwright** | Permitted form prep & E2E tests | High RAM per Chromium context; anti-bot/CAPTCHA blocks on third-party sites | Single pooled context, explicit user-triggered prep only, immediate pause/hand-off on CAPTCHA/login/auth walls. |

---

## 10. Technical Risks & Mitigations

1. **Python PATH Shadowing on Windows (`WindowsApps\python.exe`)**: Running bare `python` fails inside sandbox/shells. **Mitigation:** Standardize on `uv` + `backend/.venv` pinned to Python 3.11.3 in scripts, Makefile, and docs.
2. **Prompt Injection in Untrusted Job Descriptions**: Scraped postings could embed malicious instructions. **Mitigation:** Treat all external text as untrusted data; strict schema-validated extraction; strip HTML/scripts (`bleach`/BeautifulSoup sanitization) before UI rendering; isolate LLM system prompts from job body delimiters.
3. **Accidental / Unapproved Job Submission**: Automation bug submitting an application. **Mitigation:** Architectural invariant — `PlaywrightPreparer` has **no submit-button click implementation** in automated background runs; DB-level constraint + service guard requires an immutable `user_approvals` row before `APPROVED` state is reachable.
4. **ATS & Career Page Drift / Rate Limiting**: Companies change ATS providers or throttle requests. **Mitigation:** Standardized `BaseSourceAdapter`, per-domain token-bucket rate limiter, exponential backoff, circuit-breaker `source_health`, and declarative YAML registry.
5. **Duplicate Merging False Positives**: Merging distinct roles (e.g., Backend Intern vs Frontend Intern at same company). **Mitigation:** Primary dedup on `(source_id, external_job_id)` and canonical application URL; fuzzy title+location+description similarity only flags `possible_duplicate` for review unless exact canonical match holds.
6. **Supabase 500 MB Cap**: Unbounded raw HTML snapshots would exhaust free storage. **Mitigation:** Never persist full raw scraped HTML blobs long-term; store normalized descriptions + checksums only.

---

## 11. Missing Information & Clarifications Needed Before / During Phase 1

While Phase 0 (scaffolding, DB schema, config, CI) can start immediately upon your approval, the following inputs are needed before/during Phase 1–2:
1. **Candidate Details & Master Resume:** Full name, contact email, phone, current city, GitHub/LinkedIn/Portfolio URLs, current CGPA/percentage, exam schedule constraints (Jan–Apr 2027), and actual master resume PDF/DOCX file.
2. **Local Database Preference for Dev:** Confirm whether to default local dev to Docker Compose PostgreSQL (`infra/docker-compose.yml`) or your locally installed PostgreSQL 18 service.
3. **Ollama & Gemini Preference:** Confirm whether you plan to install/use Ollama locally (and your machine's RAM) and whether optional Gemini API integration should be wired (disabled by default).
4. **Target Company Seed Preferences:** Any specific dream companies or domains in India (FinTech, SaaS, AI startups, MNCs) to prioritize in the initial 100–150 company registry.
5. **GitHub Remote Repository:** Whether a GitHub remote URL exists yet for pushing branches and running GitHub Actions.
