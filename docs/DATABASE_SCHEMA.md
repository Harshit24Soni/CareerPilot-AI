# CAREERPILOT AI — DATABASE SCHEMA BLUEPRINT (43 TABLES)

**Status:** Locked Contract (Updated in P1-01 via ADR-007 / ADR-008)  
**Target Engine:** PostgreSQL 18 (`postgres:18-alpine` default / PG 18 local fallback / Supabase Free PG)  
**ORM & Driver:** SQLAlchemy 2.0 + `psycopg[binary]` (v3) + Alembic (`0001`–`0006`)  
**Scope:** 1:1 blueprint of all **43 tables** (`9` Candidate + `5` Companies/Sources + `9` Jobs + `6` Resume + `8` Applications + `6` Automation), normalizing `candidate_achievements` from `MASTER_SPEC.md` §13 alongside the 42 base entities in §20.

---

## 1. Global PostgreSQL 18 Standards & Conventions

1. **Primary Keys:** Every table uses `id UUID PRIMARY KEY DEFAULT gen_random_uuid()` (native PG 18 built-in; no external extension required).
2. **UTC Timestamps:** All timestamps use `TIMESTAMPTZ` stored in UTC with server default `now()`.
   - **Mutable tables** include `created_at TIMESTAMPTZ NOT NULL DEFAULT now()` and `updated_at TIMESTAMPTZ NOT NULL DEFAULT now()`.
   - **Append-only immutable tables** (`audit_logs`, `automation_errors`, `source_runs`, `job_history`, `resume_skills`, `resume_analyses`, `application_events`, `user_approvals`, `ai_analysis_runs`) **omit `updated_at`** (except where operational resolution flags require explicit tracking such as `automation_errors.is_resolved`/`resolved_at`, which still omit `updated_at` to preserve error-record immutability).
3. **Enum Representation:** Use `TEXT` + explicit `CHECK (col IN (...))` constraints paired with Python `StrEnum` models instead of PostgreSQL `CREATE TYPE ... AS ENUM` so incremental Alembic migrations remain cleanly reversible without `ALTER TYPE` lock issues.
4. **No `pgvector`:** Per `ADR-002`, semantic embeddings are cached as JSONB/local files and compared in-memory via `numpy`.
5. **Deletion Semantics:**
   - **Soft Delete (`deleted_at TIMESTAMPTZ NULL`):** `companies`, `jobs`, `resumes`, `generated_documents`, `recruiter_contacts`.
   - **Hard Referential Protection (`ON DELETE RESTRICT`):** `companies -> jobs`, `job_sources -> company_sources`, `job_sources -> jobs`, `candidate_profiles -> applications`, `jobs -> applications`, `applications -> user_approvals`, `user_approvals -> applications.current_approval_id`.
   - **Cascade Child Attributes (`ON DELETE CASCADE`):** Candidate child tables (`candidate_*`), job child tables (`job_locations`, `job_skills`, `job_dates`, `job_compensation`, `job_benefits`, `job_links`, `job_history`, `job_matches`), resume child tables (`resume_sections`, `resume_skills`, `resume_job_mappings`, `resume_analyses`), `company_sources -> source_runs`, `company_sources -> source_health`, and application child tables (`application_answers`, `application_documents`, `application_checklists`, `application_events`, `follow_ups`).
   - **Provenance Nullification (`ON DELETE SET NULL`):** Optional attribution references (`source_resume_id`, `automation_runs.id -> automation_errors.run_id`, `jobs.duplicate_of_job_id`, `jobs.company_source_id`, `resume_analyses.job_id`, `generated_documents.job_id`).
6. **Constraint & Index Naming Convention:**
   - Primary keys: `pk_<table>`
   - Foreign keys: `fk_<table>_<col>`
   - Unique constraints / unique indexes: `uq_<table>_<purpose>`
   - Non-unique indexes: `ix_<table>_<cols>`
   - Check constraints: `ck_<table>_<rule>`

---

## 2. Master 43-Table Inventory & Migration Phasing

| # | Table Name | Domain | Migration | Mutability / Delete Rule |
| :-: | :--- | :--- | :---: | :--- |
| 1 | `system_settings` | Automation (6) | `0001` (Phase 0) | Mutable (keyed config) |
| 2 | `audit_logs` | Automation (6) | `0001` (Phase 0) | **Append-only** (no `updated_at`) |
| 3 | `automation_runs` | Automation (6) | `0001` (Phase 0) | Mutable status lifecycle + `RUNNING` lock |
| 4 | `automation_errors` | Automation (6) | `0001` (Phase 0) | **Append-only** error record (no `updated_at`) |
| 5 | `notifications` | Automation (6) | `0001` (Phase 0) | Mutable read/email status |
| 6 | `candidate_profiles` | Candidate (9) | `0002` (Phase 1) | Mutable (`origin` + `is_verified`) |
| 7 | `candidate_preferences` | Candidate (9) | `0002` (Phase 1) | Mutable (1:1 `UNIQUE (candidate_id)`, `origin` + `is_verified`) |
| 8 | `candidate_availability` | Candidate (9) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`, `origin` + `is_verified`) |
| 9 | `candidate_skills` | Candidate (9) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`, `origin` + `is_verified`) |
| 10 | `candidate_projects` | Candidate (9) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`, `origin` + `is_verified`) |
| 11 | `candidate_education` | Candidate (9) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`, `origin` + `is_verified`) |
| 12 | `candidate_experience` | Candidate (9) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`, `origin` + `is_verified`) |
| 13 | `candidate_certifications` | Candidate (9) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`, `origin` + `is_verified`) |
| 14 | `candidate_achievements` | Candidate (9) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`, `origin` + `is_verified`) |
| 15 | `resumes` | Resume (6) | `0002` (Phase 1) | Soft-delete (`deleted_at`, `file_purged_at`, `archived_at`) |
| 16 | `resume_sections` | Resume (6) | `0002` (Phase 1) | Mutable child (`ON DELETE CASCADE`) |
| 17 | `resume_skills` | Resume (6) | `0002` (Phase 1) | **Append-only** per parse (`ON DELETE CASCADE`) |
| 18 | `resume_analyses` | Resume (6) | `0002` (Phase 1) | **Append-only** snapshot (`job_id` FK in `0004`) |
| 19 | `resume_job_mappings` | Resume (6) | `0002` (Phase 1) | Mutable mapping (`job_id` FK in `0004`) |
| 20 | `generated_documents` | Resume (6) | `0002` (Phase 1) | Soft-delete (`deleted_at`, `job_id` FK in `0004`) |
| 21 | `companies` | Companies/Sources (5) | `0004` (Phase 2) | Soft-delete (`deleted_at`) + `RESTRICT` from `jobs` |
| 22 | `job_sources` | Companies/Sources (5) | `0004` (Phase 2) | Mutable provider catalog + `RESTRICT` |
| 23 | `company_sources` | Companies/Sources (5) | `0004` (Phase 2) | Mutable per-company source binding |
| 24 | `source_runs` | Companies/Sources (5) | `0004` (Phase 2) | **Append-only** run telemetry (`ON DELETE CASCADE`) |
| 25 | `source_health` | Companies/Sources (5) | `0004` (Phase 2) | Mutable 1:1 (`UNIQUE (company_source_id)`) |
| 26 | `jobs` | Jobs (9) | `0004` (Phase 2) | Soft-delete (`deleted_at`) + `RESTRICT` from `applications` |
| 27 | `job_locations` | Jobs (9) | `0004` (Phase 2) | Mutable child (`ON DELETE CASCADE`) |
| 28 | `job_skills` | Jobs (9) | `0004` (Phase 2) | Mutable child (`ON DELETE CASCADE`) |
| 29 | `job_dates` | Jobs (9) | `0004` (Phase 2) | Mutable 1:1 (`UNIQUE (job_id)`) |
| 30 | `job_compensation` | Jobs (9) | `0004` (Phase 2) | Mutable 1:1 (`UNIQUE (job_id)`) |
| 31 | `job_benefits` | Jobs (9) | `0004` (Phase 2) | Mutable child (`ON DELETE CASCADE`) |
| 32 | `job_links` | Jobs (9) | `0004` (Phase 2) | Mutable child (`ON DELETE CASCADE`) |
| 33 | `job_history` | Jobs (9) | `0004` (Phase 2) | **Append-only** field/status log |
| 34 | `job_matches` | Jobs (9) | `0005` (Phase 3) | Mutable 1:1 (`UNIQUE (candidate_id, job_id)`) |
| 35 | `ai_analysis_runs` | Automation (6) | `0005` (Phase 3) | **Append-only** quota/telemetry log |
| 36 | `applications` | Applications (8) | `0006` (Phase 4) | Protected (`UNIQUE (candidate_id, job_id)`, `CHECK` gate) |
| 37 | `application_answers` | Applications (8) | `0006` (Phase 4) | Mutable child (`ON DELETE CASCADE`) |
| 38 | `application_documents` | Applications (8) | `0006` (Phase 4) | Mutable child (`ON DELETE CASCADE`) |
| 39 | `application_checklists` | Applications (8) | `0006` (Phase 4) | Mutable child (`ON DELETE CASCADE`) |
| 40 | `application_events` | Applications (8) | `0006` (Phase 4) | **Append-only** immutable timeline |
| 41 | `user_approvals` | Applications (8) | `0006` (Phase 4) | **Append-only** immutable approval record |
| 42 | `recruiter_contacts` | Applications (8) | `0006` (Phase 4) | Soft-delete (`deleted_at`) + `CHECK` parent |
| 43 | `follow_ups` | Applications (8) | `0006` (Phase 4) | Mutable child (`ON DELETE CASCADE`) |

**Count Check:** `9` Candidate + `5` Companies/Sources + `9` Jobs + `6` Resume + `8` Applications + `6` Automation = **43 tables**.  
*(Note: Per `ADR-007` (`P1-01`), candidate achievements from `MASTER_SPEC.md` §13 are modeled in a dedicated normalized `candidate_achievements` table instead of `candidate_profiles.achievements` JSONB so verification, `origin` provenance, `source_resume_id` FK, and `audit_logs` semantics match every other candidate section.)*

---

## 3. High-Level Entity Relationship Diagram

```mermaid
erDiagram
    candidate_profiles ||--|| candidate_preferences : "1:1"
    candidate_profiles ||--o{ candidate_availability : "has"
    candidate_profiles ||--o{ candidate_skills : "has"
    candidate_profiles ||--o{ candidate_projects : "has"
    candidate_profiles ||--o{ candidate_education : "has"
    candidate_profiles ||--o{ candidate_experience : "has"
    candidate_profiles ||--o{ candidate_certifications : "has"
    candidate_profiles ||--o{ candidate_achievements : "has"
    candidate_profiles ||--o{ resumes : "owns"
    resumes ||--o{ resume_sections : "contains"
    resumes ||--o{ resume_skills : "extracts"
    resumes ||--o{ resume_analyses : "analyzed_by"
    resumes ||--o{ resume_job_mappings : "mapped_for"
    resumes ||--o{ generated_documents : "source_for"

    companies ||--o{ company_sources : "monitored_via"
    job_sources ||--o{ company_sources : "provides"
    company_sources ||--o{ source_runs : "executes"
    company_sources ||--|| source_health : "tracks_1:1"

    companies ||--o{ jobs : "offers"
    job_sources ||--o{ jobs : "originates"
    company_sources ||--o{ jobs : "ingests"
    jobs ||--o{ job_locations : "located_at"
    jobs ||--o{ job_skills : "requires"
    jobs ||--|| job_dates : "dates_1:1"
    jobs ||--|| job_compensation : "comp_1:1"
    jobs ||--o{ job_benefits : "lists"
    jobs ||--o{ job_links : "links"
    jobs ||--o{ job_history : "audits"
    jobs ||--o{ job_matches : "scored_in"
    candidate_profiles ||--o{ job_matches : "matched_to"

    candidate_profiles ||--o{ applications : "submits"
    jobs ||--o{ applications : "targeted_by"
    applications ||--o{ application_answers : "contains"
    applications ||--o{ application_documents : "attaches"
    applications ||--o{ application_checklists : "verifies"
    applications ||--o{ application_events : "records"
    applications ||--o{ user_approvals : "approved_by"
    user_approvals ||--o| applications : "current_approval_id"
    applications ||--o{ follow_ups : "schedules"
    companies ||--o{ recruiter_contacts : "employed_at"
    applications ||--o{ recruiter_contacts : "associated_with"

    automation_runs ||--o{ automation_errors : "logs"
    automation_runs ||--o{ source_runs : "groups"
    automation_runs ||--o{ ai_analysis_runs : "groups"
```

---

## 4. Phase 0 Exact Locked Schema — Migration `0001_initial_core_schema` (5 Tables)

### 4.1 `system_settings`
Canonical configuration store for scoring weights, location filters, target job categories, scheduler cadence, AI provider mode, and external-AI consent flags.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `key` | `TEXT` | `NO` | — | `UNIQUE` (`uq_system_settings_key`) |
| `value` | `JSONB` | `NO` | `'{}'::jsonb` | Structured setting payload |
| `description` | `TEXT` | `YES` | `NULL` | Human-readable purpose |
| `is_sensitive` | `BOOLEAN` | `NO` | `FALSE` | Masks value in non-admin logs |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC last update time |

- **Default Seed Keys (inserted idempotently by app startup / seed helper):**
  - `scoring_weights`: `{"technical_skill_alignment": 0.25, "project_relevance": 0.20, "education_eligibility": 0.15, "role_alignment": 0.10, "experience_alignment": 0.10, "ppo_conversion_potential": 0.10, "location_and_availability": 0.10}`
  - `target_locations`: `["Bengaluru", "Pune", "Hyderabad", "Mumbai", "Delhi NCR", "Gurugram", "Noida", "Chennai", "Ahmedabad", "Indore", "Bhopal", "Jaipur", "Kolkata", "Remote India"]`
  - `target_categories`: `["Backend Developer", "Full Stack Developer", "Python Developer", "AI/ML Engineer", "Software Engineer", "Data Analyst"]`
  - `scheduler_config`: `{"enabled": true, "mode": "APSCHEDULER", "discovery_interval_minutes": 30}`
  - `ai_provider_config`: `{"mode": "DETERMINISTIC_WITH_OLLAMA", "ollama_enabled": false, "gemini_enabled": false, "external_ai_consent": false, "max_daily_gemini_requests": 50}`

### 4.2 `audit_logs` *(Append-Only — No `updated_at`)*
Immutable security and domain audit trail for authentication, settings mutations, resume verification, and approval gate decisions.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `actor` | `TEXT` | `NO` | — | e.g., `'candidate'`, `'system'`, `'scheduler'`, `'playwright_preparer'` |
| `action` | `TEXT` | `NO` | — | e.g., `'auth.login'`, `'application.approved'`, `'settings.updated'` |
| `entity_type` | `TEXT` | `NO` | — | e.g., `'application'`, `'resume'`, `'system_settings'` |
| `entity_id` | `UUID` | `YES` | `NULL` | Target entity UUID when applicable |
| `request_id` | `TEXT` | `YES` | `NULL` | Correlates with HTTP `X-Request-ID` |
| `before_state` | `JSONB` | `YES` | `NULL` | Sanitized pre-mutation snapshot |
| `after_state` | `JSONB` | `YES` | `NULL` | Sanitized post-mutation snapshot |
| `metadata` | `JSONB` | `NO` | `'{}'::jsonb` | Extra sanitized context (no secrets/tokens) |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC event time |

- **Indexes:**
  - `ix_audit_logs_entity ON audit_logs (entity_type, entity_id)`
  - `ix_audit_logs_action_created_at ON audit_logs (action, created_at DESC)`
  - `ix_audit_logs_created_at ON audit_logs (created_at DESC)`

### 4.3 `automation_runs`
Tracks top-level background automation runs and prevents concurrent overlapping runs of the same `run_type`.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `run_type` | `TEXT` | `NO` | — | `CHECK (run_type IN ('DISCOVERY', 'ELIGIBILITY_MATCHING', 'PPO_ANALYSIS', 'EXPIRATION_CHECK', 'NOTIFICATION_DIGEST'))` |
| `trigger_mode` | `TEXT` | `NO` | — | `CHECK (trigger_mode IN ('APSCHEDULER', 'GITHUB_ACTIONS', 'MANUAL_API', 'CLI'))` |
| `status` | `TEXT` | `NO` | `'RUNNING'` | `CHECK (status IN ('RUNNING', 'SUCCEEDED', 'PARTIAL_SUCCESS', 'FAILED', 'CANCELLED'))` |
| `started_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC start time |
| `ended_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC completion time |
| `summary` | `JSONB` | `NO` | `'{}'::jsonb` | Counts (`sources_checked`, `new_jobs`, etc.) |
| `error_message` | `TEXT` | `YES` | `NULL` | Sanitized summary error when failed |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC row creation |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC row update |

- **Constraints & Indexes:**
  - `ck_automation_runs_ended_after_started`: `CHECK (ended_at IS NULL OR ended_at >= started_at)`
  - **Concurrency Guard Unique Partial Index:** `uq_automation_runs_running_type ON automation_runs (run_type) WHERE status = 'RUNNING'`
  - `ix_automation_runs_type_started ON automation_runs (run_type, started_at DESC)`

### 4.4 `automation_errors` *(Append-Only Error Record — No `updated_at`)*
Captures structured module errors across discovery, AI providers, resume parsing, and form preparation.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `run_id` | `UUID` | `YES` | `NULL` | `REFERENCES automation_runs(id) ON DELETE SET NULL` |
| `module` | `TEXT` | `NO` | — | e.g., `'discovery'`, `'sources.greenhouse'`, `'matching'` |
| `severity` | `TEXT` | `NO` | `'ERROR'` | `CHECK (severity IN ('WARNING', 'ERROR', 'CRITICAL'))` |
| `error_code` | `TEXT` | `YES` | `NULL` | Machine-readable error code |
| `message` | `TEXT` | `NO` | — | Sanitized error description |
| `context` | `JSONB` | `NO` | `'{}'::jsonb` | Structured context (URL, company_source_id, etc.) |
| `is_resolved` | `BOOLEAN` | `NO` | `FALSE` | Operational triage flag |
| `resolved_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC resolution timestamp |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC error occurrence |

- **Constraints & Indexes:**
  - `ck_automation_errors_resolved_at`: `CHECK (is_resolved = FALSE OR resolved_at IS NOT NULL)`
  - `ix_automation_errors_run_id ON automation_errors (run_id)`
  - `ix_automation_errors_module_created ON automation_errors (module, created_at DESC)`
  - `ix_automation_errors_unresolved ON automation_errors (created_at DESC) WHERE is_resolved = FALSE`

### 4.5 `notifications`
Dashboard and opt-in email notifications for matches, PPO discoveries, deadlines, approval prompts, and source failures.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `category` | `TEXT` | `NO` | — | `CHECK (category IN ('EXCELLENT_MATCH', 'CONFIRMED_PPO', 'DEADLINE_REMINDER', 'APPROVAL_REMINDER', 'SOURCE_FAILURE', 'INTERVIEW_REMINDER', 'SYSTEM'))` |
| `severity` | `TEXT` | `NO` | `'INFO'` | `CHECK (severity IN ('INFO', 'SUCCESS', 'WARNING', 'CRITICAL'))` |
| `title` | `TEXT` | `NO` | — | Concise alert title |
| `body` | `TEXT` | `NO` | — | Plain-text alert body |
| `entity_type` | `TEXT` | `YES` | `NULL` | e.g., `'job'`, `'application'`, `'company_source'` |
| `entity_id` | `UUID` | `YES` | `NULL` | Target entity UUID |
| `action_url` | `TEXT` | `YES` | `NULL` | Relative SPA path (validated) |
| `is_read` | `BOOLEAN` | `NO` | `FALSE` | Read status |
| `read_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC read timestamp |
| `email_sent` | `BOOLEAN` | `NO` | `FALSE` | Set `TRUE` only when authorized email provider succeeds |
| `email_sent_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC email dispatch timestamp |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_notifications_read_at`: `CHECK (is_read = FALSE OR read_at IS NOT NULL)`
  - `ix_notifications_unread_created ON notifications (is_read, created_at DESC)`
  - `ix_notifications_category_created ON notifications (category, created_at DESC)`

---

## 5. Phase 1 Exact Locked Schema — Migrations `0002_candidate_and_resume_schema` & `0003_candidate_seed_precision` (15 Tables)

> **Migration Dependency Note for `backend-engineer`:**  
> Within `0002`, create `candidate_profiles` first, then `resumes`, then the remaining `candidate_*` tables (so `source_resume_id` FK -> `resumes(id)` resolves cleanly). Because `jobs` is created in Phase 2 (`0004`), `resume_analyses.job_id`, `resume_job_mappings.job_id`, and `generated_documents.job_id` are created as `UUID` columns with indexes in `0002`, and their `FOREIGN KEY` constraints referencing `jobs(id)` are added in `0004`. Incremental revision `0003_candidate_seed_precision` refines `candidate_profiles.email` (nullable), `candidate_education.active_backlogs` (nullable), and `candidate_education.expected_graduation_month`/`expected_graduation_year` (`ADR-009`).
>
> **Safe Downgrade Policy (`0003` -> `0002`):** Because `0002` requires `NOT NULL` on `candidate_profiles.email` and `candidate_education.active_backlogs` and lacks `expected_graduation_month`/`expected_graduation_year`, `0003.downgrade()` performs a pre-flight check and **fails closed** (`NonLosslessDowngradeError`) before any DDL if any row has `email IS NULL`, `active_backlogs IS NULL`, or populated `expected_graduation_month`/`expected_graduation_year`. It never fabricates placeholder emails or zero backlogs and never silently drops graduation precision. Lossless downgrade succeeds only when zero conflicting rows exist (or after an explicit backup and manual operator cleanup).
>
> **Provenance & Verification Standard (`ADR-008`):** Every table in §5.1 carries `origin TEXT NOT NULL DEFAULT 'USER_ENTERED'` (`CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`), `is_verified BOOLEAN NOT NULL DEFAULT FALSE`, and `verified_at TIMESTAMPTZ NULL` (`CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`). Seeded Medicaps defaults start `origin = 'SYSTEM_SEEDED', is_verified = FALSE`. Resume imports set `origin = 'RESUME_EXTRACTED'` (or `'AI_SUGGESTED'`) with `is_verified = FALSE` and never overwrite `is_verified = TRUE` rows.

### 5.1 Candidate Domain (9 Tables)

#### 5.1.1 `candidate_profiles`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `full_name` | `TEXT` | `NO` | — | Editable candidate full name |
| `email` | `TEXT` | `YES` | `NULL` | `UNIQUE` (`uq_candidate_profiles_email`, `NULL` until candidate enters real email; `0003`) |
| `phone` | `TEXT` | `YES` | `NULL` | Contact number |
| `current_city` | `TEXT` | `YES` | `NULL` | Unset (`NULL`) until candidate confirms city |
| `current_state` | `TEXT` | `YES` | `NULL` | Unset (`NULL`) until candidate confirms state |
| `country` | `TEXT` | `NO` | `'India'` | Country of residence |
| `headline` | `TEXT` | `YES` | `NULL` | Short professional headline |
| `summary` | `TEXT` | `YES` | `NULL` | Factual bio summary |
| `github_url` | `TEXT` | `YES` | `NULL` | `https?://` validated at API |
| `portfolio_url` | `TEXT` | `YES` | `NULL` | `https?://` validated at API |
| `linkedin_url` | `TEXT` | `YES` | `NULL` | `https?://` validated at API |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate (seeded/extracted defaults stay `FALSE`) |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified (`ck_candidate_profiles_verified_at`) |
| `is_active` | `BOOLEAN` | `NO` | `TRUE` | Active profile marker |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Partial Unique Index (Single-User Guard):**
  - `uq_candidate_profiles_single_active ON candidate_profiles (is_active) WHERE is_active = TRUE`
  - `ck_candidate_profiles_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_profiles_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`

#### 5.1.2 `candidate_preferences` *(1:1 with `candidate_profiles`)*
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE`, `UNIQUE` (`uq_candidate_preferences_candidate_id`) |
| `target_roles` | `JSONB` | `NO` | `'[]'::jsonb` | Target job category strings |
| `preferred_locations` | `JSONB` | `NO` | `'[]'::jsonb` | Configurable Indian cities + `'Remote India'` |
| `workplace_types` | `JSONB` | `NO` | `'["REMOTE","HYBRID","ONSITE"]'::jsonb` | Allowed arrangements |
| `preferred_employment_types` | `JSONB` | `NO` | `'["INTERNSHIP","FRESHER"]'::jsonb` | Prioritized employment types |
| `ppo_priority` | `TEXT` | `NO` | `'HIGH'` | `CHECK (ppo_priority IN ('REQUIRED', 'HIGH', 'MEDIUM', 'LOW'))` |
| `min_stipend_inr` | `INTEGER` | `YES` | `NULL` | `CHECK (min_stipend_inr IS NULL OR min_stipend_inr >= 0)` |
| `min_salary_inr` | `INTEGER` | `YES` | `NULL` | `CHECK (min_salary_inr IS NULL OR min_salary_inr >= 0)` |
| `preferred_start_from` | `DATE` | `YES` | `DATE '2027-01-01'` | Spec §3 Jan 2027 start |
| `preferred_start_to` | `DATE` | `YES` | `DATE '2027-04-30'` | Spec §3 Apr 2027 window end |
| `willing_to_continue_beyond_april` | `BOOLEAN` | `NO` | `TRUE` | Continuation subject to exams |
| `willing_to_relocate` | `BOOLEAN` | `NO` | `TRUE` | Relocation flag |
| `notes` | `TEXT` | `YES` | `NULL` | Additional preferences |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified (`ck_candidate_preferences_verified_at`) |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints:**
  - `ck_candidate_preferences_window`: `CHECK (preferred_start_to IS NULL OR preferred_start_from IS NULL OR preferred_start_to >= preferred_start_from)`
  - `ck_candidate_preferences_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_preferences_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`

#### 5.1.3 `candidate_availability`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `window_type` | `TEXT` | `NO` | — | `CHECK (window_type IN ('INTERNSHIP_WINDOW', 'EXAM_BLACKOUT', 'NOTICE_PERIOD', 'AVAILABLE_FROM', 'CONTINUATION_WINDOW'))` |
| `label` | `TEXT` | `NO` | — | e.g., `'8th Semester End-Sem Exams'` |
| `start_date` | `DATE` | `NO` | — | Window start date |
| `end_date` | `DATE` | `YES` | `NULL` | Window end date |
| `is_available` | `BOOLEAN` | `NO` | `TRUE` | `FALSE` for exam blackouts |
| `exam_name` | `TEXT` | `YES` | `NULL` | Optional exam identifier |
| `notes` | `TEXT` | `YES` | `NULL` | Constraints or flexibility notes |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified (`ck_candidate_availability_verified_at`) |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_candidate_availability_dates`: `CHECK (end_date IS NULL OR end_date >= start_date)`
  - `ck_candidate_availability_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_availability_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`
  - `ix_candidate_availability_candidate_dates ON candidate_availability (candidate_id, start_date, end_date)`

#### 5.1.4 `candidate_skills`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `skill_name` | `TEXT` | `NO` | — | Display skill name (e.g., `'FastAPI'`) |
| `normalized_name` | `TEXT` | `NO` | — | Canonical lowercase key (e.g., `'fastapi'`) |
| `category` | `TEXT` | `NO` | `'TECHNICAL'` | `CHECK (category IN ('LANGUAGE', 'FRAMEWORK', 'DATABASE', 'CLOUD_DEVOPS', 'AI_ML', 'TOOL', 'TECHNICAL', 'SOFT_SKILL'))` |
| `proficiency` | `TEXT` | `NO` | `'INTERMEDIATE'` | `CHECK (proficiency IN ('BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT'))` |
| `years_experience` | `NUMERIC(4, 1)` | `YES` | `NULL` | `CHECK (years_experience IS NULL OR years_experience >= 0)` |
| `is_primary` | `BOOLEAN` | `NO` | `FALSE` | Highlighted core skill |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified |
| `source_resume_id` | `UUID` | `YES` | `NULL` | `REFERENCES resumes(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `uq_candidate_skills_candidate_norm UNIQUE (candidate_id, normalized_name)`
  - `ck_candidate_skills_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_skills_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`
  - `ix_candidate_skills_verified ON candidate_skills (candidate_id, is_verified)`

#### 5.1.5 `candidate_projects`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `title` | `TEXT` | `NO` | — | Project title |
| `role` | `TEXT` | `YES` | `NULL` | Candidate role in project |
| `tech_stack` | `JSONB` | `NO` | `'[]'::jsonb` | Array of normalized/display tech strings |
| `description` | `TEXT` | `NO` | — | Factual project summary |
| `highlights` | `JSONB` | `NO` | `'[]'::jsonb` | Verified bullet points |
| `repo_url` | `TEXT` | `YES` | `NULL` | GitHub/GitLab URL |
| `live_url` | `TEXT` | `YES` | `NULL` | Deployed demo URL |
| `start_date` | `DATE` | `YES` | `NULL` | Start date |
| `end_date` | `DATE` | `YES` | `NULL` | End date |
| `is_current` | `BOOLEAN` | `NO` | `FALSE` | Ongoing project flag |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified |
| `source_resume_id` | `UUID` | `YES` | `NULL` | `REFERENCES resumes(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_candidate_projects_dates`: `CHECK (end_date IS NULL OR start_date IS NULL OR end_date >= start_date)`
  - `ck_candidate_projects_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_projects_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`
  - `ix_candidate_projects_candidate ON candidate_projects (candidate_id, is_verified)`

#### 5.1.6 `candidate_education`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `degree` | `TEXT` | `NO` | — | e.g., `'B.Tech Computer Science and Engineering'` |
| `field_of_study` | `TEXT` | `YES` | `NULL` | e.g., `'Computer Science and Engineering'` |
| `institution` | `TEXT` | `NO` | — | e.g., `'Medicaps University'` |
| `batch_label` | `TEXT` | `YES` | `NULL` | e.g., `'2023-2027'` |
| `start_date` | `DATE` | `YES` | `NULL` | Enrollment date (`NULL` unless exact day known) |
| `graduation_date` | `DATE` | `YES` | `NULL` | Exact graduation day (`NULL` unless exact day known) |
| `expected_graduation_month` | `INTEGER` | `YES` | `NULL` | `1..12` month (e.g., `6` for June 2027; added in `0003`) |
| `expected_graduation_year` | `INTEGER` | `YES` | `NULL` | `1950..2100` year (e.g., `2027`; added in `0003`) |
| `is_current` | `BOOLEAN` | `NO` | `TRUE` | Active enrollment flag |
| `cgpa` | `NUMERIC(4, 2)` | `YES` | `NULL` | `CHECK (cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 10))` |
| `percentage` | `NUMERIC(5, 2)` | `YES` | `NULL` | `CHECK (percentage IS NULL OR (percentage >= 0 AND percentage <= 100))` |
| `active_backlogs` | `INTEGER` | `YES` | `NULL` | `CHECK (active_backlogs IS NULL OR active_backlogs >= 0)` (`NULL` = unknown; `0003`) |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified |
| `source_resume_id` | `UUID` | `YES` | `NULL` | `REFERENCES resumes(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_candidate_education_expected_graduation_month`: `CHECK (expected_graduation_month IS NULL OR (expected_graduation_month >= 1 AND expected_graduation_month <= 12))`
  - `ck_candidate_education_expected_graduation_year`: `CHECK (expected_graduation_year IS NULL OR (expected_graduation_year >= 1950 AND expected_graduation_year <= 2100))`
  - `ck_candidate_education_active_backlogs`: `CHECK (active_backlogs IS NULL OR active_backlogs >= 0)`
  - `ck_candidate_education_dates`: `CHECK (graduation_date IS NULL OR start_date IS NULL OR graduation_date >= start_date)`
  - `ck_candidate_education_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_education_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`
  - `ix_candidate_education_candidate ON candidate_education (candidate_id, is_verified)`

#### 5.1.7 `candidate_experience`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `company_name` | `TEXT` | `NO` | — | Organization name |
| `role_title` | `TEXT` | `NO` | — | Role title |
| `employment_type` | `TEXT` | `NO` | `'INTERNSHIP'` | `CHECK (employment_type IN ('INTERNSHIP', 'FULL_TIME', 'PART_TIME', 'CONTRACT', 'FREELANCE', 'OPEN_SOURCE'))` |
| `location` | `TEXT` | `YES` | `NULL` | City / Remote |
| `workplace_type` | `TEXT` | `NO` | `'UNSPECIFIED'` | `CHECK (workplace_type IN ('REMOTE', 'HYBRID', 'ONSITE', 'UNSPECIFIED'))` |
| `start_date` | `DATE` | `NO` | — | Start date |
| `end_date` | `DATE` | `YES` | `NULL` | End date |
| `is_current` | `BOOLEAN` | `NO` | `FALSE` | Current role flag |
| `description` | `TEXT` | `YES` | `NULL` | Role description |
| `highlights` | `JSONB` | `NO` | `'[]'::jsonb` | Verified achievement bullets |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified |
| `source_resume_id` | `UUID` | `YES` | `NULL` | `REFERENCES resumes(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_candidate_experience_dates`: `CHECK (end_date IS NULL OR end_date >= start_date)`
  - `ck_candidate_experience_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_experience_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`
  - `ix_candidate_experience_candidate ON candidate_experience (candidate_id, is_verified)`

#### 5.1.8 `candidate_certifications`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `name` | `TEXT` | `NO` | — | Certification name |
| `issuer` | `TEXT` | `NO` | — | Issuing authority |
| `credential_id` | `TEXT` | `YES` | `NULL` | Credential ID |
| `credential_url` | `TEXT` | `YES` | `NULL` | Verification URL |
| `issued_date` | `DATE` | `YES` | `NULL` | Issue date |
| `expires_date` | `DATE` | `YES` | `NULL` | Expiration date |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified |
| `source_resume_id` | `UUID` | `YES` | `NULL` | `REFERENCES resumes(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_candidate_certifications_dates`: `CHECK (expires_date IS NULL OR issued_date IS NULL OR expires_date >= issued_date)`
  - `ck_candidate_certifications_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_certifications_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`
  - `ix_candidate_certifications_candidate ON candidate_certifications (candidate_id, is_verified)`

#### 5.1.9 `candidate_achievements` *(Normalized per ADR-007)*
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `title` | `TEXT` | `NO` | — | Achievement / award / competition title |
| `category` | `TEXT` | `NO` | `'AWARD'` | `CHECK (category IN ('AWARD', 'HACKATHON', 'COMPETITION', 'SCHOLARSHIP', 'PUBLICATION', 'OPEN_SOURCE', 'LEADERSHIP', 'OTHER'))` |
| `issuer` | `TEXT` | `YES` | `NULL` | Organizing body / institution |
| `achieved_date` | `DATE` | `YES` | `NULL` | Date awarded / achieved |
| `description` | `TEXT` | `YES` | `NULL` | Factual context (rank, cohort size, outcome) |
| `url` | `TEXT` | `YES` | `NULL` | `https?://` evidence URL validated at API |
| `origin` | `TEXT` | `NO` | `'USER_ENTERED'` | `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))` |
| `is_verified` | `BOOLEAN` | `NO` | `FALSE` | Explicit candidate verification gate |
| `verified_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when verified |
| `source_resume_id` | `UUID` | `YES` | `NULL` | `REFERENCES resumes(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_candidate_achievements_category`: `CHECK (category IN ('AWARD', 'HACKATHON', 'COMPETITION', 'SCHOLARSHIP', 'PUBLICATION', 'OPEN_SOURCE', 'LEADERSHIP', 'OTHER'))`
  - `ck_candidate_achievements_origin`: `CHECK (origin IN ('SYSTEM_SEEDED', 'USER_ENTERED', 'RESUME_EXTRACTED', 'AI_SUGGESTED'))`
  - `ck_candidate_achievements_verified_at`: `CHECK (is_verified = FALSE OR verified_at IS NOT NULL)`
  - `ix_candidate_achievements_candidate ON candidate_achievements (candidate_id, is_verified)`

---

### 5.2 Resume Domain (6 Tables)

#### 5.2.1 `resumes`
Stores uploaded candidate resumes, preserves the active master resume permanently unless explicitly replaced via `/set-master`, and tracks safe physical-file retention when a non-master resume is deleted.

| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `version_label` | `TEXT` | `NO` | — | e.g., `'Master Resume v1'` |
| `original_filename` | `TEXT` | `NO` | — | Sanitized display-only filename (never used as path) |
| `file_path` | `TEXT` | `NO` | — | Server-generated relative object key `resumes/<candidate_id>/<uuid4>.<ext>` |
| `file_hash` | `TEXT` | `NO` | — | SHA-256 hex digest |
| `file_size_bytes` | `INTEGER` | `NO` | — | `CHECK (file_size_bytes > 0 AND file_size_bytes <= 10485760)` (`10 MiB` cap) |
| `mime_type` | `TEXT` | `NO` | — | `CHECK (mime_type IN ('application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'))` |
| `is_master` | `BOOLEAN` | `NO` | `FALSE` | Master resume marker (always `FALSE` on upload; requires explicit `/set-master`) |
| `parse_status` | `TEXT` | `NO` | `'PENDING'` | `CHECK (parse_status IN ('PENDING', 'PARSING', 'PARSED', 'FAILED'))` |
| `parsed_text` | `TEXT` | `YES` | `NULL` | Extracted plain text (cleared on physical purge; never logged) |
| `parsed_payload` | `JSONB` | `YES` | `NULL` | Structured extraction output + provenance tags (cleared on physical purge; never logged) |
| `parse_error` | `TEXT` | `YES` | `NULL` | Sanitized extraction failure message (zero tracebacks or document content) |
| `parsed_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC parse completion time |
| `archived_at` | `TIMESTAMPTZ` | `YES` | `NULL` | Set when replaced as master (original file kept intact) |
| `deleted_at` | `TIMESTAMPTZ` | `YES` | `NULL` | Soft delete (blocked with `409` when `is_master = TRUE`; metadata row retained for `source_resume_id` provenance) |
| `file_purged_at` | `TIMESTAMPTZ` | `YES` | `NULL` | UTC timestamp when unreferenced non-master physical file was purged from `STORAGE_ROOT` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC upload time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Constraints & Indexes:**
  - `ck_resumes_file_size`: `CHECK (file_size_bytes > 0 AND file_size_bytes <= 10485760)`
  - `uq_resumes_single_active_master ON resumes (candidate_id) WHERE is_master = TRUE AND archived_at IS NULL AND deleted_at IS NULL`
  - `ix_resumes_candidate_created ON resumes (candidate_id, created_at DESC)`
  - `ix_resumes_candidate_hash ON resumes (candidate_id, file_hash) WHERE deleted_at IS NULL`
- **DOCX ZIP-Bomb & File Safety Invariants (`ADR-008`):** Before `python-docx` opens an uploaded DOCX, storage validation enforces `<= 250` ZIP entries, `<= 25 MiB` total uncompressed bytes verified via bounded chunk reads, `<= 10 MiB` max single entry, `<= 100:1` compression ratio (for entries `> 1 MiB`), and presence of `[Content_Types].xml` + `word/document.xml`, while rejecting encrypted OLE2 containers (`\xD0\xCF\x11\xE0`) and encrypted PDFs (`PdfReader.is_encrypted`).
- **Retention & Purge Rule:** Deleting a non-master resume (`DELETE /resumes/{id}`) sets `deleted_at = now()`, unlinks the physical file under `STORAGE_ROOT` + sets `file_purged_at = now()` (and nulls `parsed_text`/`parsed_payload`) only when unreferenced by active `generated_documents` (Phase 1) and `application_documents` (Phase 4 once `0006` lands), and retains the `resumes` metadata row so `candidate_*.source_resume_id` (`ON DELETE SET NULL`) and `audit_logs` remain intact. **Deferred Phase 4 Requirement:** `backend/app/modules/resume/repository.py` checks `generated_documents` in Phase 1 and MUST be extended in Phase 4 (`0006`) to check active `application_documents` references before any physical resume file purge is extended.

#### 5.2.2 `resume_sections`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `resume_id` | `UUID` | `NO` | — | `REFERENCES resumes(id) ON DELETE CASCADE` |
| `section_type` | `TEXT` | `NO` | — | `CHECK (section_type IN ('SUMMARY', 'EDUCATION', 'EXPERIENCE', 'PROJECTS', 'SKILLS', 'CERTIFICATIONS', 'ACHIEVEMENTS', 'OTHER'))` |
| `heading` | `TEXT` | `NO` | — | Original extracted heading |
| `display_order` | `INTEGER` | `NO` | `0` | Section sequence |
| `raw_content` | `TEXT` | `NO` | — | Extracted section text |
| `structured_content` | `JSONB` | `YES` | `NULL` | Parsed items prior to verification |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Index:** `ix_resume_sections_resume_order ON resume_sections (resume_id, display_order)`

#### 5.2.3 `resume_skills` *(Append-Only per Parse)*
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `resume_id` | `UUID` | `NO` | — | `REFERENCES resumes(id) ON DELETE CASCADE` |
| `skill_name` | `TEXT` | `NO` | — | Extracted skill label |
| `normalized_name` | `TEXT` | `NO` | — | Normalized skill key |
| `section_type` | `TEXT` | `YES` | `NULL` | Source section type |
| `confidence` | `NUMERIC(4, 3)` | `NO` | `1.000` | `CHECK (confidence >= 0 AND confidence <= 1)` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC extraction time |

- **Unique Constraint:** `uq_resume_skills_resume_norm UNIQUE (resume_id, normalized_name)`

#### 5.2.4 `resume_analyses` *(Append-Only Analysis Snapshot)*
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `resume_id` | `UUID` | `NO` | — | `REFERENCES resumes(id) ON DELETE CASCADE` |
| `job_id` | `UUID` | `YES` | `NULL` | FK `REFERENCES jobs(id) ON DELETE SET NULL` added in `0003` |
| `target_role` | `TEXT` | `YES` | `NULL` | Target role when analyzed without a specific job |
| `ats_score` | `NUMERIC(5, 2)` | `YES` | `NULL` | `CHECK (ats_score IS NULL OR (ats_score >= 0 AND ats_score <= 100))` |
| `ats_keywords` | `JSONB` | `NO` | `'[]'::jsonb` | Extracted ATS keywords |
| `matched_keywords` | `JSONB` | `NO` | `'[]'::jsonb` | Present keywords |
| `missing_keywords` | `JSONB` | `NO` | `'[]'::jsonb` | Missing keywords |
| `recommendations` | `JSONB` | `NO` | `'[]'::jsonb` | Actionable factual recommendations |
| `missing_profile_fields` | `JSONB` | `NO` | `'[]'::jsonb` | Gaps requiring candidate input |
| `analyzer_mode` | `TEXT` | `NO` | `'DETERMINISTIC'` | `CHECK (analyzer_mode IN ('DETERMINISTIC', 'OLLAMA', 'GEMINI', 'HYBRID'))` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC analysis time |

- **Index:** `ix_resume_analyses_resume_job ON resume_analyses (resume_id, job_id, created_at DESC)`

#### 5.2.5 `resume_job_mappings`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `resume_id` | `UUID` | `NO` | — | `REFERENCES resumes(id) ON DELETE CASCADE` |
| `job_id` | `UUID` | `NO` | — | FK `REFERENCES jobs(id) ON DELETE CASCADE` added in `0003` |
| `selected_skill_ids` | `JSONB` | `NO` | `'[]'::jsonb` | Verified `candidate_skills.id` list |
| `selected_project_ids` | `JSONB` | `NO` | `'[]'::jsonb` | Verified `candidate_projects.id` list |
| `selected_experience_ids` | `JSONB` | `NO` | `'[]'::jsonb` | Verified `candidate_experience.id` list |
| `keyword_priority_map` | `JSONB` | `NO` | `'{}'::jsonb` | Highlight priorities for tailoring |
| `relevance_score` | `NUMERIC(5, 2)` | `YES` | `NULL` | `CHECK (relevance_score IS NULL OR (relevance_score >= 0 AND relevance_score <= 100))` |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Unique Constraint:** `uq_resume_job_mappings_resume_job UNIQUE (resume_id, job_id)`

#### 5.2.6 `generated_documents`
| Column | PostgreSQL Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `UUID` | `NO` | `gen_random_uuid()` | `PRIMARY KEY` |
| `candidate_id` | `UUID` | `NO` | — | `REFERENCES candidate_profiles(id) ON DELETE CASCADE` |
| `source_resume_id` | `UUID` | `YES` | `NULL` | `REFERENCES resumes(id) ON DELETE SET NULL` |
| `job_id` | `UUID` | `YES` | `NULL` | FK `REFERENCES jobs(id) ON DELETE SET NULL` added in `0003` |
| `doc_type` | `TEXT` | `NO` | — | `CHECK (doc_type IN ('RESUME_DOCX', 'RESUME_PDF', 'COVER_LETTER_DOCX', 'COVER_LETTER_PDF'))` |
| `title` | `TEXT` | `NO` | — | Display document title |
| `target_role` | `TEXT` | `YES` | `NULL` | Target role label |
| `file_path` | `TEXT` | `NO` | — | Private storage path |
| `file_hash` | `TEXT` | `NO` | — | SHA-256 hex digest |
| `file_size_bytes` | `INTEGER` | `NO` | — | `CHECK (file_size_bytes > 0)` |
| `mime_type` | `TEXT` | `NO` | — | `CHECK (mime_type IN ('application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'))` |
| `template_key` | `TEXT` | `NO` | `'calm_ats_v1'` | Generator template key |
| `generation_mode` | `TEXT` | `NO` | `'DETERMINISTIC'` | `CHECK (generation_mode IN ('DETERMINISTIC', 'OLLAMA', 'GEMINI', 'HYBRID'))` |
| `factual_verification_passed` | `BOOLEAN` | `NO` | `FALSE` | Must be `TRUE` before attachment to an application |
| `factual_verification_report` | `JSONB` | `NO` | `'{}'::jsonb` | Traceability check against verified candidate tables |
| `archived_at` | `TIMESTAMPTZ` | `YES` | `NULL` | Archive timestamp |
| `deleted_at` | `TIMESTAMPTZ` | `YES` | `NULL` | Soft-delete timestamp |
| `created_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC creation time |
| `updated_at` | `TIMESTAMPTZ` | `NO` | `now()` | UTC update time |

- **Index:** `ix_generated_documents_candidate_job ON generated_documents (candidate_id, job_id, created_at DESC) WHERE deleted_at IS NULL`

---

## 6. Phases 2–4 Locked Contracts & Invariants (Migrations `0004`–`0006` — 23 Tables)

### 6.1 Migration `0004` — Companies, Sources & Normalized Jobs (13 Tables + `0002` Job FKs)

#### Companies & Sources Domain (5 Tables)

1. **`companies`** *(Soft-delete: `deleted_at`)*
   - Key columns: `id UUID PK`, `name TEXT NOT NULL`, `normalized_name TEXT NOT NULL`, `domain TEXT NULL`, `industry TEXT NULL`, `careers_url TEXT NULL`, `headquarters_city TEXT NULL`, `headquarters_country TEXT NULL`, `is_target_priority BOOLEAN NOT NULL DEFAULT FALSE`, `notes TEXT NULL`, `deleted_at TIMESTAMPTZ NULL`, `created_at`, `updated_at`.
   - Partial unique indexes:
     - `uq_companies_normalized_name ON companies (normalized_name) WHERE deleted_at IS NULL`
     - `uq_companies_domain ON companies (domain) WHERE domain IS NOT NULL AND deleted_at IS NULL`

2. **`job_sources`** *(Global Provider Catalog — Mutable, `ON DELETE RESTRICT`)*
   - Represents ATS/ingestion **providers** (distinct from per-company bindings in `company_sources`).
   - Key columns: `id UUID PK`, `provider_key TEXT NOT NULL UNIQUE` (`CHECK (provider_key IN ('greenhouse', 'lever', 'ashby', 'workday', 'career_page', 'alert_ingest', 'manual_url'))`), `display_name TEXT NOT NULL`, `adapter_class TEXT NOT NULL`, `default_rate_limit_rpm INTEGER NOT NULL DEFAULT 30`, `default_frequency_minutes INTEGER NOT NULL DEFAULT 30`, `requires_user_consent BOOLEAN NOT NULL DEFAULT FALSE`, `is_enabled BOOLEAN NOT NULL DEFAULT TRUE`, `config_schema JSONB NOT NULL DEFAULT '{}'::jsonb`, `created_at`, `updated_at`.

3. **`company_sources`** *(Per-Company Board Bindings — Mutable)*
   - Key columns: `id UUID PK`, `company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE`, `job_source_id UUID NOT NULL REFERENCES job_sources(id) ON DELETE RESTRICT`, `board_id TEXT NULL`, `careers_url TEXT NULL`, `feed_url TEXT NULL`, `frequency_minutes INTEGER NOT NULL DEFAULT 30` (`CHECK (frequency_minutes >= 5)`), `is_enabled BOOLEAN NOT NULL DEFAULT TRUE`, `integration_status TEXT NOT NULL DEFAULT 'ACTIVE'` (`CHECK (integration_status IN ('ACTIVE', 'PAUSED', 'DEGRADED', 'DISABLED', 'PENDING_SETUP'))`), `adapter_config JSONB NOT NULL DEFAULT '{}'::jsonb`, `last_checked_at TIMESTAMPTZ NULL`, `created_at`, `updated_at`.
   - Unique indexes:
     - `uq_company_sources_company_provider_board ON company_sources (company_id, job_source_id, board_id) WHERE board_id IS NOT NULL`
     - `uq_company_sources_company_provider_null_board ON company_sources (company_id, job_source_id) WHERE board_id IS NULL`

4. **`source_runs`** *(Append-Only Telemetry — No `updated_at`)*
   - Key columns: `id UUID PK`, `company_source_id UUID NOT NULL REFERENCES company_sources(id) ON DELETE CASCADE`, `automation_run_id UUID NULL REFERENCES automation_runs(id) ON DELETE SET NULL`, `started_at TIMESTAMPTZ NOT NULL DEFAULT now()`, `ended_at TIMESTAMPTZ NULL`, `status TEXT NOT NULL` (`CHECK (status IN ('RUNNING', 'SUCCEEDED', 'FAILED', 'RATE_LIMITED', 'SKIPPED'))`), `retrieved_count INTEGER NOT NULL DEFAULT 0`, `new_count INTEGER NOT NULL DEFAULT 0`, `updated_count INTEGER NOT NULL DEFAULT 0`, `duplicate_count INTEGER NOT NULL DEFAULT 0`, `failure_count INTEGER NOT NULL DEFAULT 0`, `http_status INTEGER NULL`, `error_details JSONB NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`.
   - Index: `ix_source_runs_source_started ON source_runs (company_source_id, started_at DESC)`.

5. **`source_health`** *(1:1 Mutable Circuit Breaker)*
   - Key columns: `id UUID PK`, `company_source_id UUID NOT NULL UNIQUE REFERENCES company_sources(id) ON DELETE CASCADE`, `consecutive_failures INTEGER NOT NULL DEFAULT 0` (`CHECK (consecutive_failures >= 0)`), `last_success_at TIMESTAMPTZ NULL`, `last_failure_at TIMESTAMPTZ NULL`, `next_retry_at TIMESTAMPTZ NULL`, `circuit_state TEXT NOT NULL DEFAULT 'CLOSED'` (`CHECK (circuit_state IN ('CLOSED', 'OPEN', 'HALF_OPEN'))`), `last_error_message TEXT NULL`, `created_at`, `updated_at`.

#### Jobs Domain (8 Tables in `0004`; `job_matches` in `0005`)

6. **`jobs`** *(Soft-delete: `deleted_at`, `ON DELETE RESTRICT` from `companies` and `job_sources`)*
   - Key columns:
     - `id UUID PK`
     - `company_id UUID NOT NULL REFERENCES companies(id) ON DELETE RESTRICT`
     - `job_source_id UUID NOT NULL REFERENCES job_sources(id) ON DELETE RESTRICT`
     - `company_source_id UUID NULL REFERENCES company_sources(id) ON DELETE SET NULL` *(nullable for manual URL / user alert ingestions)*
     - `external_job_id TEXT NULL`
     - `canonical_url TEXT NULL`
     - `canonical_url_hash TEXT NULL` *(SHA-256 of normalized application/listing URL)*
     - `duplicate_of_job_id UUID NULL REFERENCES jobs(id) ON DELETE SET NULL`
     - `dedup_status TEXT NOT NULL DEFAULT 'PRIMARY'` (`CHECK (dedup_status IN ('PRIMARY', 'POSSIBLE_DUPLICATE', 'DUPLICATE'))`)
     - `dedup_reason TEXT NULL`
     - `title TEXT NOT NULL`, `normalized_title TEXT NOT NULL`, `department TEXT NULL`, `category TEXT NULL`
     - `employment_type TEXT NOT NULL DEFAULT 'OTHER'` (`CHECK (employment_type IN ('INTERNSHIP', 'FRESHER', 'FULL_TIME', 'CONTRACT', 'OTHER'))`)
     - `description_html_sanitized TEXT NULL`, `description_text TEXT NOT NULL`, `description_hash TEXT NULL`
     - `eligibility_requirements JSONB NOT NULL DEFAULT '{}'::jsonb` *(structured extracted degree, batch, CGPA, skills, branch)*
     - `ppo_status TEXT NOT NULL DEFAULT 'UNKNOWN'` (`CHECK (ppo_status IN ('CONFIRMED', 'POSSIBLE', 'UNKNOWN'))`)
     - `ppo_tier TEXT NOT NULL DEFAULT 'NONE'` (`CHECK (ppo_tier IN ('GUARANTEED_PPO', 'PERFORMANCE_BASED_PPO', 'POSSIBLE_CONVERSION', 'NONE'))`)
     - `ppo_evidence_type TEXT NULL` (`CHECK (ppo_evidence_type IS NULL OR ppo_evidence_type IN ('JOB_DESCRIPTION', 'INTERNSHIP_PAGE', 'RECRUITMENT_FAQ', 'OFFICIAL_ANNOUNCEMENT'))`)
     - `ppo_evidence_url TEXT NULL`, `ppo_excerpt TEXT NULL`, `ppo_confidence NUMERIC(4, 3) NULL` (`CHECK (ppo_confidence IS NULL OR (ppo_confidence >= 0 AND ppo_confidence <= 1))`), `ppo_verified_at TIMESTAMPTZ NULL`
     - `current_status TEXT NOT NULL DEFAULT 'ACTIVE'` (`CHECK (current_status IN ('ACTIVE', 'EXPIRED', 'CLOSED'))`)
     - `first_discovered_at TIMESTAMPTZ NOT NULL DEFAULT now()`, `last_verified_at TIMESTAMPTZ NOT NULL DEFAULT now()`, `expired_at TIMESTAMPTZ NULL`, `deleted_at TIMESTAMPTZ NULL`, `created_at`, `updated_at`
   - **Mandatory Deduplication Partial Unique Indexes:**
     - `uq_jobs_source_external_id ON jobs (company_source_id, external_job_id) WHERE external_job_id IS NOT NULL AND deleted_at IS NULL`
     - `uq_jobs_canonical_url_hash ON jobs (canonical_url_hash) WHERE canonical_url_hash IS NOT NULL AND deleted_at IS NULL`
   - **DB Invariant:** `ck_jobs_duplicate_self_ref`: `CHECK (duplicate_of_job_id IS NULL OR duplicate_of_job_id <> id)`.
   - **Indexes:** `ix_jobs_status_discovered (current_status, first_discovered_at DESC) WHERE deleted_at IS NULL`, `ix_jobs_company_status (company_id, current_status) WHERE deleted_at IS NULL`, `ix_jobs_ppo_status (ppo_status, ppo_tier) WHERE deleted_at IS NULL`.

7. **`job_locations`** *(Mutable child `ON DELETE CASCADE`)*
   - `id UUID PK`, `job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE`, `city TEXT NULL`, `normalized_city TEXT NULL`, `state TEXT NULL`, `country TEXT NOT NULL DEFAULT 'India'`, `workplace_type TEXT NOT NULL DEFAULT 'UNSPECIFIED'` (`CHECK (workplace_type IN ('REMOTE', 'HYBRID', 'ONSITE', 'UNSPECIFIED'))`), `state_restriction_notes TEXT NULL`, `is_primary BOOLEAN NOT NULL DEFAULT TRUE`, `created_at`, `updated_at`.
   - Index: `ix_job_locations_city_workplace (normalized_city, workplace_type)`.

8. **`job_skills`** *(Mutable child `ON DELETE CASCADE`)*
   - `id UUID PK`, `job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE`, `skill_name TEXT NOT NULL`, `normalized_name TEXT NOT NULL`, `requirement_type TEXT NOT NULL DEFAULT 'REQUIRED'` (`CHECK (requirement_type IN ('REQUIRED', 'PREFERRED'))`), `created_at`, `updated_at`.
   - Unique: `uq_job_skills_job_norm_req UNIQUE (job_id, normalized_name, requirement_type)`.

9. **`job_dates`** *(1:1 Mutable `ON DELETE CASCADE`)*
   - `id UUID PK`, `job_id UUID NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE`, `published_at TIMESTAMPTZ NULL`, `deadline_at TIMESTAMPTZ NULL`, `expected_start_date DATE NULL`, `internship_duration_months NUMERIC(4, 1) NULL` (`CHECK (internship_duration_months IS NULL OR internship_duration_months > 0)`), `created_at`, `updated_at`.
   - Index: `ix_job_dates_deadline (deadline_at)`, `ix_job_dates_expected_start (expected_start_date)`.

10. **`job_compensation`** *(1:1 Mutable `ON DELETE CASCADE`)*
    - `id UUID PK`, `job_id UUID NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE`, `stipend_min NUMERIC(12, 2) NULL`, `stipend_max NUMERIC(12, 2) NULL`, `salary_min NUMERIC(12, 2) NULL`, `salary_max NUMERIC(12, 2) NULL`, `currency TEXT NOT NULL DEFAULT 'INR'`, `period TEXT NOT NULL DEFAULT 'MONTHLY'` (`CHECK (period IN ('MONTHLY', 'ANNUAL', 'HOURLY', 'TOTAL', 'UNSPECIFIED'))`), `raw_compensation_text TEXT NULL`, `created_at`, `updated_at`.
    - Check: `CHECK ((stipend_min IS NULL OR stipend_max IS NULL OR stipend_max >= stipend_min) AND (salary_min IS NULL OR salary_max IS NULL OR salary_max >= salary_min))`.

11. **`job_benefits`** *(Mutable child `ON DELETE CASCADE`)*
    - `id UUID PK`, `job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE`, `benefit_type TEXT NOT NULL`, `description TEXT NOT NULL`, `created_at`, `updated_at`.

12. **`job_links`** *(Mutable child `ON DELETE CASCADE`)*
    - `id UUID PK`, `job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE`, `link_type TEXT NOT NULL` (`CHECK (link_type IN ('APPLICATION', 'ORIGINAL', 'REFERRAL', 'CAREERS', 'PPO_EVIDENCE'))`), `url TEXT NOT NULL`, `is_primary BOOLEAN NOT NULL DEFAULT FALSE`, `created_at`, `updated_at`.
    - Unique: `uq_job_links_job_type_url UNIQUE (job_id, link_type, url)`.

13. **`job_history`** *(Append-Only Field/Status Log — No `updated_at`)*
    - `id UUID PK`, `job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE`, `change_type TEXT NOT NULL` (`CHECK (change_type IN ('DISCOVERED', 'STATUS_CHANGED', 'PPO_UPDATED', 'DEDUP_UPDATED', 'DETAILS_UPDATED', 'EXPIRED', 'CLOSED'))`), `field_name TEXT NULL`, `old_value JSONB NULL`, `new_value JSONB NULL`, `source_run_id UUID NULL REFERENCES source_runs(id) ON DELETE SET NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`.
    - Index: `ix_job_history_job_created ON job_history (job_id, created_at DESC)`.

14. **Deferred `0002` FKs added in `0004`:**
    - `ALTER TABLE resume_analyses ADD CONSTRAINT fk_resume_analyses_job_id FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE SET NULL;`
    - `ALTER TABLE resume_job_mappings ADD CONSTRAINT fk_resume_job_mappings_job_id FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE;`
    - `ALTER TABLE generated_documents ADD CONSTRAINT fk_generated_documents_job_id FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE SET NULL;`

---

### 6.2 Migration `0005` — Eligibility, Matching & AI Telemetry (2 Tables)

1. **`job_matches`** *(1:1 per Candidate-Job pair; `ON DELETE CASCADE`)*
   - `id UUID PK`
   - `candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE CASCADE`
   - `job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE`
   - `eligibility_status TEXT NOT NULL` (`CHECK (eligibility_status IN ('ELIGIBLE', 'REVIEW_REQUIRED', 'INELIGIBLE'))`)
   - `eligibility_reasons JSONB NOT NULL DEFAULT '[]'::jsonb` *(array of structured rule checks `{rule, status, reason, missing_info}`)*
   - `total_score NUMERIC(5, 2) NOT NULL DEFAULT 0.00` (`CHECK (total_score >= 0 AND total_score <= 100)`)
   - `match_category TEXT NOT NULL` (`CHECK (match_category IN ('EXCELLENT', 'GOOD', 'POTENTIAL', 'LOW'))`)
   - **7 Sub-Scores (0..100 raw component scores):** `skill_score NUMERIC(5, 2)`, `project_score NUMERIC(5, 2)`, `education_score NUMERIC(5, 2)`, `role_score NUMERIC(5, 2)`, `experience_score NUMERIC(5, 2)`, `ppo_score NUMERIC(5, 2)`, `location_availability_score NUMERIC(5, 2)`
   - `weights_snapshot JSONB NOT NULL DEFAULT '{}'::jsonb`
   - `missing_skills JSONB NOT NULL DEFAULT '[]'::jsonb`
   - `explanation JSONB NOT NULL DEFAULT '{}'::jsonb`
   - `confidence NUMERIC(4, 3) NOT NULL DEFAULT 1.000` (`CHECK (confidence >= 0 AND confidence <= 1)`)
   - `scoring_mode TEXT NOT NULL DEFAULT 'DETERMINISTIC'` (`CHECK (scoring_mode IN ('DETERMINISTIC', 'SEMANTIC_LOCAL', 'OLLAMA', 'GEMINI', 'HYBRID'))`)
   - `is_saved BOOLEAN NOT NULL DEFAULT FALSE`, `saved_at TIMESTAMPTZ NULL`
   - `is_shortlisted BOOLEAN NOT NULL DEFAULT FALSE`, `shortlisted_at TIMESTAMPTZ NULL`
   - `scored_at TIMESTAMPTZ NOT NULL DEFAULT now()`, `created_at`, `updated_at`
   - **Unique Constraint:** `uq_job_matches_candidate_job UNIQUE (candidate_id, job_id)`
   - **DB Invariant:** `ck_job_matches_ineligible_not_excellent`: `CHECK (eligibility_status <> 'INELIGIBLE' OR match_category <> 'EXCELLENT')` *(AI must not override hard eligibility failures, `MASTER_SPEC.md` §15)*
   - **Indexes:** `ix_job_matches_candidate_score (candidate_id, eligibility_status, total_score DESC)`, `ix_job_matches_saved (candidate_id, is_saved, saved_at DESC) WHERE is_saved = TRUE`.

2. **`ai_analysis_runs`** *(Append-Only Telemetry — No `updated_at`)*
   - `id UUID PK`, `automation_run_id UUID NULL REFERENCES automation_runs(id) ON DELETE SET NULL`, `job_id UUID NULL REFERENCES jobs(id) ON DELETE SET NULL`, `resume_id UUID NULL REFERENCES resumes(id) ON DELETE SET NULL`, `task_type TEXT NOT NULL` (`CHECK (task_type IN ('MATCH_EXPLANATION', 'PPO_EXTRACTION', 'RESUME_PARSE', 'RESUME_ANALYSIS', 'COVER_LETTER', 'ANSWER_DRAFT'))`), `provider TEXT NOT NULL` (`CHECK (provider IN ('DETERMINISTIC', 'SENTENCE_TRANSFORMERS', 'OLLAMA', 'GEMINI'))`), `model TEXT NOT NULL`, `prompt_tokens INTEGER NOT NULL DEFAULT 0`, `completion_tokens INTEGER NOT NULL DEFAULT 0`, `latency_ms INTEGER NOT NULL DEFAULT 0`, `status TEXT NOT NULL` (`CHECK (status IN ('SUCCEEDED', 'FAILED', 'SKIPPED_BUDGET', 'SKIPPED_CONSENT', 'TIMEOUT'))`), `error_message TEXT NULL`, `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`.
   - Index: `ix_ai_analysis_runs_provider_created (provider, created_at DESC)`.

---

### 6.3 Migration `0006` — Applications, Approval Gate, Contacts & Follow-Ups (8 Tables)

> **Migration Dependency Note (`0006`):**  
> Create `applications` first (with `current_approval_id UUID NULL`), create `user_approvals` referencing `applications(id) ON DELETE RESTRICT`, then execute `ALTER TABLE applications ADD CONSTRAINT fk_applications_current_approval FOREIGN KEY (current_approval_id) REFERENCES user_approvals(id) ON DELETE RESTRICT;` followed by the `CHECK` guard.

1. **`applications`** *(Protected Lifecycle Record — `ON DELETE RESTRICT` from `candidate_profiles`, `jobs`, `user_approvals`)*
   - `id UUID PK`
   - `candidate_id UUID NOT NULL REFERENCES candidate_profiles(id) ON DELETE RESTRICT`
   - `job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE RESTRICT`
   - `state TEXT NOT NULL DEFAULT 'DRAFT'` (`CHECK (state IN ('DRAFT', 'PREPARING', 'READY_FOR_REVIEW', 'AWAITING_APPROVAL', 'APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED', 'NEEDS_REVISION', 'FAILED', 'EXPIRED', 'WITHDRAWN'))`)
   - `tracker_stage TEXT NOT NULL DEFAULT 'SHORTLISTED'` (`CHECK (tracker_stage IN ('DISCOVERED', 'SHORTLISTED', 'RESUME_PREPARED', 'AWAITING_APPROVAL', 'APPLIED', 'ASSESSMENT_RECEIVED', 'INTERVIEW_SCHEDULED', 'REJECTED', 'SELECTED', 'WITHDRAWN'))`)
   - `current_approval_id UUID NULL` *(FK -> `user_approvals(id) ON DELETE RESTRICT`)*
   - `application_method TEXT NOT NULL DEFAULT 'COMPANY_PORTAL'` (`CHECK (application_method IN ('COMPANY_PORTAL', 'ATS_DIRECT', 'REFERRAL', 'EMAIL_AUTHORIZED', 'MANUAL_EXTERNAL'))`)
   - `recommended_channel_url TEXT NULL`
   - `strategy_summary JSONB NOT NULL DEFAULT '{}'::jsonb`
   - `selected_resume_id UUID NULL REFERENCES resumes(id) ON DELETE SET NULL`
   - `selected_generated_doc_id UUID NULL REFERENCES generated_documents(id) ON DELETE SET NULL`
   - `selected_cover_letter_doc_id UUID NULL REFERENCES generated_documents(id) ON DELETE SET NULL`
   - `snapshot_hash TEXT NULL` *(SHA-256 of canonical review payload prepared for approval)*
   - `confirmation_reference TEXT NULL`
   - `confirmation_notes TEXT NULL`
   - `confirmation_artifact_path TEXT NULL`
   - `submitted_at TIMESTAMPTZ NULL`
   - `confirmation_recorded_at TIMESTAMPTZ NULL`
   - `created_at`, `updated_at` *(No hard delete or casual soft-delete; withdrawal uses `state = 'WITHDRAWN'`)*
   - **Duplicate Application Guard:** `uq_applications_candidate_job UNIQUE (candidate_id, job_id)`
   - **Mandatory DB Approval Gate Constraint:**  
     `ck_applications_approval_gate`: `CHECK (state NOT IN ('APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED') OR current_approval_id IS NOT NULL)`
   - **Confirmation Invariant:**  
     `ck_applications_confirmation_recorded`: `CHECK (state <> 'CONFIRMATION_RECORDED' OR (submitted_at IS NOT NULL AND confirmation_recorded_at IS NOT NULL))`

2. **`user_approvals`** *(Append-Only Immutable Approval Ledger — No `updated_at`)*
   - `id UUID PK`
   - `application_id UUID NOT NULL REFERENCES applications(id) ON DELETE RESTRICT`
   - `decision TEXT NOT NULL` (`CHECK (decision IN ('APPROVED', 'REVISION_REQUESTED', 'REJECTED'))`)
   - `approved_by TEXT NOT NULL` *(verified single-user actor identifier)*
   - `approved_at TIMESTAMPTZ NOT NULL DEFAULT now()`
   - `snapshot_hash TEXT NOT NULL` *(must match `applications.snapshot_hash` at decision time)*
   - `snapshot_payload JSONB NOT NULL` *(immutable frozen review snapshot: target URL, attached docs, answers)*
   - `notes TEXT NULL`
   - `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`
   - Index: `ix_user_approvals_application_created ON user_approvals (application_id, created_at DESC)`.

3. **`application_answers`** *(Mutable child `ON DELETE CASCADE`)*
   - `id UUID PK`, `application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE`, `field_key TEXT NOT NULL`, `question_text TEXT NOT NULL`, `answer_text TEXT NOT NULL`, `source_type TEXT NOT NULL DEFAULT 'VERIFIED_PROFILE'` (`CHECK (source_type IN ('VERIFIED_PROFILE', 'AI_DRAFTED', 'CANDIDATE_EDITED'))`), `is_verified BOOLEAN NOT NULL DEFAULT FALSE`, `verified_at TIMESTAMPTZ NULL`, `created_at`, `updated_at`.
   - Unique: `uq_application_answers_app_field UNIQUE (application_id, field_key)`.

4. **`application_documents`** *(Mutable child `ON DELETE CASCADE`)*
   - `id UUID PK`, `application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE`, `resume_id UUID NULL REFERENCES resumes(id) ON DELETE RESTRICT`, `generated_document_id UUID NULL REFERENCES generated_documents(id) ON DELETE RESTRICT`, `document_role TEXT NOT NULL` (`CHECK (document_role IN ('RESUME', 'COVER_LETTER', 'PORTFOLIO_ATTACHMENT', 'OTHER'))`), `is_primary BOOLEAN NOT NULL DEFAULT FALSE`, `created_at`, `updated_at`.
   - Check: `CHECK ((resume_id IS NOT NULL) OR (generated_document_id IS NOT NULL))`.
   - **Phase 4 Resume-Purge Requirement (Deferred from `P1-04`):** Before extending `resume/repository.py` purge logic in Phase 4, extend the active-reference check (`has_active_generated_document_references()` -> combined reference guard) to inspect `application_documents.resume_id` so referenced physical resume files cannot be purged.

5. **`application_checklists`** *(Mutable child `ON DELETE CASCADE`)*
   - `id UUID PK`, `application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE`, `item_key TEXT NOT NULL`, `label TEXT NOT NULL`, `is_required BOOLEAN NOT NULL DEFAULT TRUE`, `is_completed BOOLEAN NOT NULL DEFAULT FALSE`, `completed_at TIMESTAMPTZ NULL`, `notes TEXT NULL`, `created_at`, `updated_at`.
   - Unique: `uq_application_checklists_app_item UNIQUE (application_id, item_key)`.

6. **`application_events`** *(Append-Only Immutable Timeline — No `updated_at`)*
   - `id UUID PK`, `application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE`, `event_type TEXT NOT NULL` (`CHECK (event_type IN ('STATE_CHANGED', 'STAGE_CHANGED', 'PREPARED', 'APPROVAL_REQUESTED', 'APPROVED', 'REVISION_REQUESTED', 'SUBMITTED', 'CONFIRMATION_RECORDED', 'FOLLOW_UP_ADDED', 'NOTE'))`), `from_state TEXT NULL`, `to_state TEXT NULL`, `from_stage TEXT NULL`, `to_stage TEXT NULL`, `actor TEXT NOT NULL`, `payload JSONB NOT NULL DEFAULT '{}'::jsonb`, `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`.
   - Index: `ix_application_events_app_created ON application_events (application_id, created_at ASC)`.

7. **`recruiter_contacts`** *(Soft-delete: `deleted_at`, Public / User-Entered Only)*
   - `id UUID PK`
   - `company_id UUID NULL REFERENCES companies(id) ON DELETE SET NULL`
   - `application_id UUID NULL REFERENCES applications(id) ON DELETE SET NULL`
   - `full_name TEXT NOT NULL`
   - `role_title TEXT NULL`
   - `email TEXT NULL`
   - `linkedin_url TEXT NULL`
   - `source_type TEXT NOT NULL` (`CHECK (source_type IN ('PUBLIC_CAREERS_PAGE', 'PUBLIC_POSTING', 'USER_ENTERED', 'REFERRAL_USER_PROVIDED'))`)
   - `source_url TEXT NULL`
   - `notes TEXT NULL`
   - `deleted_at TIMESTAMPTZ NULL`, `created_at`, `updated_at`
   - **Parent Binding Invariant:** `ck_recruiter_contacts_parent`: `CHECK (company_id IS NOT NULL OR application_id IS NOT NULL)`

8. **`follow_ups`** *(Mutable child `ON DELETE CASCADE`)*
   - `id UUID PK`, `application_id UUID NOT NULL REFERENCES applications(id) ON DELETE CASCADE`, `recruiter_contact_id UUID NULL REFERENCES recruiter_contacts(id) ON DELETE SET NULL`, `follow_up_type TEXT NOT NULL` (`CHECK (follow_up_type IN ('STATUS_CHECK', 'THANK_YOU', 'ASSESSMENT_FOLLOW_UP', 'INTERVIEW_FOLLOW_UP', 'OFFER_FOLLOW_UP', 'CUSTOM'))`), `due_at TIMESTAMPTZ NOT NULL`, `status TEXT NOT NULL DEFAULT 'PENDING'` (`CHECK (status IN ('PENDING', 'COMPLETED', 'DISMISSED', 'OVERDUE'))`), `notes TEXT NULL`, `completed_at TIMESTAMPTZ NULL`, `created_at`, `updated_at`.
   - Index: `ix_follow_ups_status_due ON follow_ups (status, due_at ASC)`.
