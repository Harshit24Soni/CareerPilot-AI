# CAREERPILOT AI — ARCHITECTURE DECISION RECORDS (DECISIONS)

All architectural and cross-module interface decisions made by the Lead Orchestrator are logged here.

---

## ADR-001: Coordinator-Driven Teamwork Over Swarm Mode
- **Date:** 2026-11-27
- **Status:** Accepted
- **Context:** CareerPilot AI requires tightly coupled database, API, UI, and safety-gate contracts across 13 modules and strict consultation before coding (`ORCHESTRATOR_INSTRUCTIONS.md` §3–§5).
- **Decision:** Use Coordinator-Driven Teamwork (`define_subagent` + `invoke_subagent` with isolated git worktrees/branches per writer) rather than Swarm mode, activating only specialists required for the active phase.
- **Consequences:** Prevents concurrent schema drift and file collisions; enforces `STEP G` QA verification prior to merging any branch to `main`.

## ADR-002: Pinned PostgreSQL 18 Docker Default & Incremental Alembic Migrations (`0001`–`0005`)
- **Date:** 2026-11-27
- **Status:** Accepted
- **Context:** Local PostgreSQL 18 is installed on Windows, and Docker Desktop is available. Freezing all 42 tables in Phase 0 (`0001`) before Phase 2–4 discovery/AI/automation implementation creates premature schema churn.
- **Decision:**
  1. Pin Docker Compose to `postgres:18-alpine` (mounting `/var/lib/postgresql`, default host port `${POSTGRES_PORT:-5433}:5432` to avoid port `5432` collision with local PG 18) as the default local dev DB, keeping local PostgreSQL 18 as documented fallback.
  2. Lock the full 42-table ERD blueprint in `docs/DATABASE_SCHEMA.md` (`P0-02`), while executing Alembic migrations incrementally per phase (`0001` 5 core/audit/settings tables in Phase 0; `0002`–`0005` in Phases 1–4) with `backend-engineer` as the sole migration author.
  3. Omit `pgvector`; cache embeddings in JSONB/disk and compare in-memory via `numpy`.
- **Consequences:** Clean, testable Phase 0 baseline migration without divergent Alembic heads or unnecessary custom Postgres images.

## ADR-003: Phase 2 Normalization Placement & `matching/ppo/` Boundary
- **Date:** 2026-11-27
- **Status:** Accepted
- **Context:** `MASTER_SPEC.md` §28 lists normalization under Phase 3, while ingestion adapters in Phase 2 (`MASTER_SPEC.md` §9, §12) naturally emit normalized jobs and deduplicate at write time. Also §16 describes a dedicated PPO module.
- **Decision:** Execute job normalization, deduplication, and expiration tracking inside Phase 2 (`discovery`/`jobs` with `discovery-engineer`), and house PPO analysis as a cohesive subpackage `app/modules/matching/ppo/` fetching external pages only via the shared rate-limited `sources` HTTP client and persisting PPO fields via `jobs` service interfaces.
- **Consequences:** Eliminates unnormalized raw job storage between Phase 2 and Phase 3 and avoids duplicate HTTP clients.

## ADR-004: `uv` + Python 3.11.3 + `psycopg[binary]` v3 Tooling Standard
- **Date:** 2026-11-27
- **Status:** Accepted
- **Context:** Windows `WindowsApps\python.exe` shadows bare `python` on `PATH`. Both async FastAPI and sync Alembic need a reliable PostgreSQL driver without MSVC build failures.
- **Decision:** Pin `.python-version` to `3.11.3`, invoke all Python commands via `uv run` / `scripts/dev.ps1`, standardize on `psycopg[binary]` (v3) with unified `DATABASE_URL` SSL parameter normalization, and keep heavy ML dependencies (`sentence-transformers`/`torch`) in optional `[project.optional-dependencies] ai`.
- **Consequences:** Reproducible zero-friction Windows/Linux/CI runs and fast `< 3 min` CI builds.

## ADR-005: Single-User Auth & Protected Candidate Documents
- **Date:** 2026-11-27
- **Status:** Accepted
- **Context:** CareerPilot AI stores sensitive candidate PII, master/tailored resumes, approval records, and application answers, and may be accessed via local Vite (`localhost`), Vercel Hobby (`https://` with Chrome PNA), or API/Playwright clients. `MASTER_SPEC.md` §25–§26 require API authorization and private candidate documents.
- **Decision:**
  1. Implement single-user authentication in `core/security.py` supporting both `Authorization: Bearer <token>` and `HttpOnly; SameSite=Lax` HMAC-signed session cookies (`cp_session`, `Secure=true` in production/HTTPS) via `/api/v1/auth/{login,logout,session}`.
  2. Unconditionally enforce `require_auth` (`401` RFC 7807 on missing/invalid/expired credentials) on `/api/v1/candidate/*`, `/api/v1/resumes/*` (including binary document downloads with `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, and `STORAGE_ROOT` path-traversal checks), `/api/v1/applications/*`, `/api/v1/settings`, `/api/v1/audit/*`, and all mutating endpoints.
  3. Enforce explicit `ALLOWED_ORIGINS` CORS allowlisting (no `*` with credentials) and Chrome Private Network Access preflight (`Access-Control-Allow-Private-Network: true`) for allowlisted origins.
- **Consequences:** Private candidate profiles and resumes cannot be read or downloaded unauthenticated even in local development, while allowing seamless browser cookie and API Bearer token workflows.

## ADR-006: Canonical API Envelopes & DB-Enforced Approval Gate
- **Date:** 2026-11-27
- **Status:** Accepted
- **Context:** Multiple frontend views and backend modules interact across 42 database tables, and `MASTER_SPEC.md` §19 & §29.10 forbid any application submission without explicit human approval. Relying solely on application-layer `if` checks risks accidental state bypasses or inconsistent error/pagination shapes.
- **Decision:**
  1. Lock a single canonical `PaginatedResponse<T>` (`items`, `total`, `page`, `page_size`, `total_pages`) and a single sanitized RFC 7807 `ProblemDetail` (`type`, `title`, `status`, `detail`, `errors`, `request_id`) across all `/api/v1` endpoints, masking internal stack traces/SQL when `DEBUG=false`.
  2. Enforce the Human Approval Gate at **both** the API/service layer and PostgreSQL 18 schema level: `applications.current_approval_id` references append-only `user_approvals.id` (`ON DELETE RESTRICT`), `CHECK (state NOT IN ('APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED') OR current_approval_id IS NOT NULL)` prevents skipping approval, `UNIQUE (candidate_id, job_id)` prevents duplicate applications, and `POST /applications/{id}/approve` requires a matching SHA-256 `snapshot_hash` of the frozen review payload.
  3. Represent enums as `TEXT` + PostgreSQL `CHECK` constraints paired with Python `StrEnum` models for clean, reversible Alembic migrations (`0001`–`0005`).
- **Consequences:** Strong defense-in-depth guarantees that no background worker, Playwright script, or API bug can fabricate an approval or submit an unapproved or duplicate application.
