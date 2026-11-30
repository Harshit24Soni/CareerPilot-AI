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


## ADR-007: Normalized `candidate_achievements` Model & 43-Table Reconciliation (`P1-01`)
- **Date:** 2026-11-30
- **Status:** Accepted
- **Context:** `API_DESIGN.md` §4.1 exposed full REST CRUD and explicit item verification (`/achievements`, `POST /achievements/{item_id}/verify`, `source_resume_id` provenance), whereas `DATABASE_SCHEMA.md` and `ARCHITECTURE.md` previously embedded achievements inside `candidate_profiles.achievements JSONB` to keep a literal 8-table Candidate count (`42` total tables). Storing achievements in a JSONB blob prevents relational `FOREIGN KEY (source_resume_id) REFERENCES resumes(id) ON DELETE SET NULL`, row-level `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)` constraints, indexed verification filtering, and uniform `audit_logs` per-item history.
- **Decision:** Replace `candidate_profiles.achievements JSONB` with a dedicated normalized `candidate_achievements` table (`CandidateAchievement` SQLAlchemy 2.0 ORM model) created in Phase 1 Alembic migration `0002_candidate_and_resume_schema`. All `6` verifiable qualification sections (`skills`, `projects`, `education`, `experience`, `certifications`, `achievements`) now share an identical relational structure (`candidate_id ON DELETE CASCADE`, `origin`, `is_verified`, `verified_at`, `source_resume_id ON DELETE SET NULL`). Total platform table count becomes **43 tables** (`9` Candidate + `5` Companies/Sources + `9` Jobs + `6` Resume + `8` Applications + `6` Automation), with `15` tables in Migration `0002`.
- **Consequences:** Eliminates schema/API mismatch cleanly before `P1-02` models or `0002` migrations are written; `import-resume` and verification endpoints treat `achievements` uniformly with zero JSONB array mutation hazards.

## ADR-008: Candidate Data Provenance (`origin`), Master Confirmation & Resume Security/Retention (`P1-01`)
- **Date:** 2026-11-30
- **Status:** Accepted
- **Context:** Phase 1 conditional authorization requires strict separation between initial system defaults (`SYSTEM_SEEDED`), manual candidate edits (`USER_ENTERED`), deterministic extraction (`RESUME_EXTRACTED`), optional AI enrichment (`AI_SUGGESTED`), and explicit human verification (`is_verified = TRUE`), plus hardened PDF/DOCX ingestion (ZIP bomb mitigation, encrypted/malformed safety, server-generated storage paths, no PII/content logging, explicit confirmation for even the first master resume, and safe non-master deletion retention).
- **Decision:**
  1. **Uniform Provenance Column (`origin`):** Add `origin TEXT NOT NULL DEFAULT 'USER_ENTERED'` (`CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`) alongside `is_verified BOOLEAN NOT NULL DEFAULT FALSE` and `verified_at TIMESTAMPTZ NULL` (`CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`) to `candidate_profiles`, `candidate_preferences`, `candidate_availability`, `candidate_skills`, `candidate_projects`, `candidate_education`, `candidate_experience`, `candidate_certifications`, and `candidate_achievements`. Initial Medicaps B.Tech CSE 2023–2027 defaults are created with `origin = 'SYSTEM_SEEDED', is_verified = FALSE` and remain fully editable.
  2. **Non-Overwrite Verification Invariant:** Resume extraction and `POST /api/v1/candidate/profile/import-resume/{resume_id}` always create/update items with `is_verified = FALSE`, `verified_at = NULL`, `source_resume_id = resume_id`, and **never** overwrite or demote any existing `is_verified = TRUE` record. Editing verified fields resets `is_verified = FALSE, verified_at = NULL` unless explicitly verified, and every verification or import mutation writes an append-only `audit_logs` record capturing prior/after state and `source_resume_id`.
  3. **Explicit Master Designation:** `POST /api/v1/resumes/upload` ALWAYS creates resumes with `is_master = FALSE` (no `set_as_master` shortcut on upload, even for the first uploaded resume). Designating or replacing the active master requires an explicit `POST /api/v1/resumes/{id}/set-master` call with `{ "confirm_master_designation": true }`, executing an atomic transaction that archives any prior master (`is_master = FALSE, archived_at = now()`) while preserving its stored file permanently.
  4. **Upload, DOCX ZIP-Bomb & Encrypted File Controls:** Enforce `10 MiB` (`10,485,760` bytes) bounded streaming upload cap, MIME + magic-byte validation (`%PDF-`, `PK\x03\x04`), rejection of encrypted/OLE2 containers (`\xD0\xCF\x11\xE0`, `reader.is_encrypted`), and DOCX ZIP bounds before `python-docx` parsing (`<= 250` entries, `<= 25 MiB` total uncompressed bytes verified during chunked reading, `<= 10 MiB` max single entry, compression ratio guard `<= 100:1` above `1 MiB`, no path-traversal entries). Malformed or encrypted files never leak tracebacks or partial text.
  5. **Private Storage, No-PII Logging & Safe Deletion Retention:** Uploaded filenames are sanitized for display (`original_filename`) and never used as filesystem keys; storage keys are server-generated `resumes/<candidate_id>/<uuid4>.<ext>` inside `STORAGE_ROOT` with zero public/static routes and zero logging of raw bytes, `parsed_text`, `parsed_payload`, or PII. Deleting an active master returns `409 Conflict`; deleting a non-master sets `resumes.deleted_at = now()`, unlinks the physical file and stamps `file_purged_at = now()` (clearing `parsed_text`/`parsed_payload`) when unreferenced by `generated_documents`/`application_documents`, while retaining the soft-deleted `resumes` metadata row (`id`, `version_label`, `file_hash`) so `source_resume_id` provenance and `audit_logs` stay intact.
- **Consequences:** All Phase 1 data integrity, privacy, ZIP-bomb resilience, and provenance audit requirements are enforced structurally at the schema, service, and API contract layers before `P1-02` begins.


## ADR-009: Forward Migration `0003` & Precision-Faithful Initial Candidate Seed (`P1-02` Revision)
- **Date:** 2026-12-01
- **Status:** Accepted
- **Context:** Product Owner review of `P1-02` (`7d6c90d`) identified over-specific defaults in initial candidate seeding: placeholder `email` (`candidate@careerpilot.local`), unconfirmed `current_city`/`current_state` (`Indore`/`Madhya Pradesh`), exact `start_date` (`2023-08-01`) and `graduation_date` (`2027-06-30`) when only batch `2023-2027` and expected graduation `June 2027` are known, and `active_backlogs = 0` instead of `NULL` (unknown). Because `0002_candidate_and_resume_schema` had already been applied to local PostgreSQL 18 databases and pushed to `main` (`7d6c90d`), silently mutating `0002` in place would cause silent drift on already-migrated databases.
- **Decision:**
  1. **Append Incremental Forward Revision `0003_candidate_seed_precision`:** Preserve `0002_candidate_and_resume_schema` untouched and add reversible forward migration `0003` (`down_revision = "0002_candidate_and_resume_schema"`), shifting planned Phase 2–4 migrations to `0004`–`0006`.
  2. **Model Precision Adjustments:** Make `candidate_profiles.email` nullable (`TEXT NULL` with `uq_candidate_profiles_email` allowing multiple `NULL`s in PostgreSQL), make `candidate_education.active_backlogs` nullable (`INTEGER NULL` with `CHECK (active_backlogs IS NULL OR active_backlogs >= 0)`, zero assumed default), and add `expected_graduation_month` (`1..12`) + `expected_graduation_year` (`1950..2100`) to `candidate_education` so `June 2027` is structured accurately without inventing a day of month.
  3. **Precision-Faithful Seed (`seed.py`):** Seed only confirmed facts (`Harshit Soni`, `B.Tech Computer Science and Engineering`, `Medicaps University`, `batch_label="2023-2027"`, `expected_graduation_month=6`, `expected_graduation_year=2027`, Jan–Apr 2027 internship/continuation windows, `ppo_priority="HIGH"`), leaving `email=None`, `phone=None`, `current_city=None`, `current_state=None`, `start_date=None`, `graduation_date=None`, `cgpa=None`, `percentage=None`, and `active_backlogs=None`, all tagged `origin='SYSTEM_SEEDED', is_verified=False`.
  4. **Fail-Closed Non-Lossless Downgrade Policy (`0003` -> `0002`):** Because `0002` forbids `NULL` in `candidate_profiles.email` and `candidate_education.active_backlogs` and lacks `expected_graduation_month`/`expected_graduation_year`, a lossless downgrade is impossible once rows rely on those `0003` capabilities. `0003_candidate_seed_precision.downgrade()` executes a pre-flight check before any DDL and raises `NonLosslessDowngradeError` if any row has `email IS NULL`, `active_backlogs IS NULL`, or populated `expected_graduation_month`/`expected_graduation_year`. It never substitutes placeholder emails or `0` backlogs and never silently deletes candidate rows or drops graduation precision; schema rollback succeeds cleanly only when zero conflicting rows exist (e.g., clean DB or after explicit backup/operator remediation).
- **Consequences:** Preserves clean immutable Alembic history across existing and fresh environments while guaranteeing zero fabricated candidate precision, zero false zero-backlog assumptions, and fail-closed downgrade protection against accidental data corruption or loss.
