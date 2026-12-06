# CAREERPILOT AI — TEST REPORT

**Owner:** `qa-engineer`  
**Rule:** Record verbatim execution results only (commit SHA, branch, exact command, pass/fail/skip counts, coverage %, and raw summary output). No fabricated or extrapolated metrics.

## Recorded Test Runs

### 1. `P0-01` — `.gitignore` Secret & Artifact Exclusion Verification
- **Branch:** `main`
- **Command:** `git check-ignore -v .env .env.local .venv/ backend/__pycache__/ frontend/node_modules/ frontend/playwright-report/ uploads/resume.pdf backend/storage/doc.docx backup.sql secret.pem; git check-ignore -v .env.example infra/postgres/init.sql`
- **Result:** Passed (exit code `0`)
- **Summary:** All sensitive/env/venv/node_modules/upload/dump paths ignored; `.env.example` and `infra/postgres/init.sql` permitted.

### 2. `P0-03` — PostgreSQL 18 Docker Compose & Script Live Verification
- **Branch:** `main`
- **Commands & Verbatim Outputs:**
  - `docker info --format '{{.ServerVersion}}'`: `29.8.2`
  - `docker-compose -f infra/docker-compose.yml up -d --wait`: `Container careerpilot-postgres Healthy`
  - `docker exec careerpilot-postgres pg_isready -U careerpilot -d careerpilot_test`: `/run/postgresql:5432 - accepting connections`
  - `docker exec careerpilot-postgres psql -U careerpilot -l`: `careerpilot` and `careerpilot_test` databases (`UTF8`) created
  - `docker exec careerpilot-postgres psql -U careerpilot -d careerpilot_test -c "SELECT version();"`:
    `PostgreSQL 18.7 on x86_64-pc-linux-musl, compiled by gcc (Alpine 15.2.0) 15.2.0, 64-bit`
  - `scripts/dev.ps1` PowerShell `Parser::ParseFile`: `DEV_PS1_PARSE_OK` (`0` syntax errors)

### 3. `P0-05` — Alembic Migration Round-Trip & Drift Check (`careerpilot_test`, PostgreSQL 18.7)
- **Branch:** `feat/P0-05-core-alembic` (`6fbcc03`, merged into `main` `8a6f5e9`)
- **Commands & Verbatim Outputs:**
  - `alembic -x db_url=.../careerpilot_test upgrade head`: `Running upgrade  -> 0001_initial_core_schema, Initial Phase 0 core schema: settings, audit logs, automation runs/errors, notifications.`
  - `alembic -x db_url=.../careerpilot_test downgrade base`: `Running downgrade 0001_initial_core_schema -> , Initial Phase 0 core schema: settings, audit logs, automation runs/errors, notifications.`
  - `alembic -x db_url=.../careerpilot_test upgrade head`: `Running upgrade  -> 0001_initial_core_schema, Initial Phase 0 core schema: settings, audit logs, automation runs/errors, notifications.`
  - `alembic -x db_url=.../careerpilot_test check`: `No new upgrade operations detected.`
  - `docker exec careerpilot-postgres psql -U careerpilot -d careerpilot_test -c "\dt"`: `6 rows` (`alembic_version`, `audit_logs`, `automation_errors`, `automation_runs`, `notifications`, `system_settings`).

### 4. `P0-07` — Integrated Backend Suite & Live Server Verification (`main`)
- **`uv run --no-sync ruff check app tests alembic`:** `All checks passed!`
- **`uv run --no-sync ruff check --select S app tests alembic`:** `All checks passed!`
- **`uv run --no-sync mypy app`:** `Success: no issues found in 31 source files`
- **`uv run --no-sync pytest --cov=app -v` (`careerpilot_test` PostgreSQL 18.7):**
  `TOTAL 812 79 90%` — **`37 passed in 8.53s`** (`0` failed, `0` skipped; includes `test_alembic_roundtrip_and_zero_metadata_drift`, `test_automation_runs_concurrency_guard_and_check_constraints`, `test_settings_errors_and_notifications_constraints`, `test_health_and_auth`, and all unit suites).
- **Live FastAPI (`python -m app --host 127.0.0.1 --port 8019`) + Live PostgreSQL 18.7 Probe:**
  - `GET /api/v1/health` -> `200 ok`
  - `GET /api/v1/health/ready` -> `200 ready` (`checks.database.status == "ok"`)
  - `GET /api/v1/settings` (unauthenticated) -> `401 Unauthorized`
  - `POST /api/v1/auth/login` -> `GET /api/v1/settings` (Bearer token) -> `200` (`['scoring_weights', 'target_locations', 'target_categories', 'scheduler_config', 'ai_provider_config']`)

### 5. `P0-07` — Integrated Frontend Suite (`main`)
- **`npm run typecheck` (`tsc --noEmit`):** exit `0`
- **`npm run lint` (`eslint .`):** exit `0`
- **`npm test` (`vitest run`):** `Test Files 6 passed (6)`, `Tests 30 passed (30)` (`0` skipped)
- **`npm run build` (`tsc --noEmit && vite build`):** `dist/index.html` (`0.49 kB`), CSS (`16.47 kB`), JS (`259.38 kB`), `✓ built in 13.18s`

### 6. `P0-07` — CI YAML, Live GitHub Actions Run & Security Dependency Scans (`main`)
- **`.github/workflows/ci.yml` (`yaml.safe_load`):** `YAML_VALID: True`, `JOBS: ['backend', 'frontend']`
- **Backend Pytest with CI Env Vars (`61d4d53`):** `37 passed in 11.06s` (`0` failed, `0` skipped, `90%` coverage)
- **Live GitHub Actions CI Runs on `origin/main`:**
  - Run `46382692532` (on `61d4d53`): `status=completed`, `conclusion=success` (`https://github.com/Harshit24Soni/CareerPilot-AI/actions/runs/46382692532`) — `Frontend` & `Backend` jobs `completed success`.
  - Final Phase 0 Run `46382948321` (on `e06b747`): `status=completed`, `conclusion=success` (`https://github.com/Harshit24Soni/CareerPilot-AI/actions/runs/46382948321`):
    - `Frontend (Typecheck, Lint, Test, Build)`: `completed success`
    - `Backend (Lint, Typecheck, Migrate, Pytest)`: `completed success`
- **`uvx pip-audit`:** `No known vulnerabilities found`
- **`npm audit --omit=dev --audit-level=high`:** `0` High/Critical (`2` moderate in `react-router` 6.x; dev-only `tinypool`/`esbuild` findings in `vitest`/`vite` noted in `SECURITY.md` & `DEFECT_LOG.md`).


### 7. `P1-01` — Contract Reconciliation, Parsing Dependency Lock & Regression Verification (`main`)
- **`uv lock` & `uv sync --frozen` (`backend/`):** Resolved `111` packages; installed `lxml==6.2.0`, `pypdf==5.9.0`, `python-docx==1.2.0`, `python-multipart==0.0.34` (`exit 0`).
- **`uv run --no-sync ruff check app tests alembic`:** `All checks passed!`
- **`uv run --no-sync ruff check --select S app tests alembic`:** `All checks passed!`
- **`uv run --no-sync mypy app`:** `Success: no issues found in 31 source files`
- **`uv run --no-sync pytest --cov=app -v` (`careerpilot_test` PostgreSQL 18.7):** `37 passed in 10.14s` (`TOTAL 812 79 90%`, `0` failed, `0` skipped).
- **`uvx pip-audit --local`:** `No known vulnerabilities found` (`exit 0`).
- **Frontend Regression (`frontend/`):**
  - `npm run typecheck` (`tsc --noEmit`): `exit 0`
  - `npm run lint` (`eslint .`): `exit 0`
  - `npm test` (`vitest run`): `Test Files 6 passed (6)`, `Tests 30 passed (30)` (`0` skipped)
  - `npm run build` (`vite build`): `dist/index.html` (`0.49 kB`), CSS (`16.47 kB`), JS (`259.38 kB`), `✓ built in 15.02s`
- **Independent Reviews (`P1-01`):** `qa-engineer` -> `PASS` (zero contradictions across 43-table schema, API DTOs, ADR-007/008, and lockfile); `security-reviewer` -> `SECURITY APPROVED`.


### 8. `P1-02` — Phase 1 Models (`15` Tables), Seed & Alembic `0002` Verification (`main`)
- **`P1-01` GitHub Actions CI Confirmation (`9b5b220`):** Run `46485652780` (`status=completed`, `conclusion=success`) — `Backend (Lint, Typecheck, Migrate, Pytest)`: `completed success`; `Frontend (Typecheck, Lint, Test, Build)`: `completed success`.
- **`uv lock --check` & `uv sync --frozen` (`backend/`):** `Resolved 111 packages in 2ms`, `Checked 49 packages in 12ms` (`exit 0`).
- **Alembic `0002` Live PostgreSQL 18 Round-Trip & Drift Check (`backend/`):**
  - `uv run --no-sync alembic upgrade head`: `Running upgrade 0001_initial_core_schema -> 0002_candidate_and_resume_schema, Phase 1 schema: 9 Candidate tables (incl. CandidateAchievement) and 6 Resume tables.`
  - `uv run --no-sync alembic check`: `No new upgrade operations detected.`
  - `uv run --no-sync alembic downgrade 0001_initial_core_schema`: `Running downgrade 0002_candidate_and_resume_schema -> 0001_initial_core_schema, Phase 1 schema: 9 Candidate tables (incl. CandidateAchievement) and 6 Resume tables.`
  - `uv run --no-sync alembic upgrade head` -> `alembic check`: `No new upgrade operations detected.`
- **`uv run --no-sync ruff check app tests alembic`:** `All checks passed!`
- **`uv run --no-sync ruff check --select S app tests alembic`:** `All checks passed!`
- **`uv run --no-sync mypy app`:** `Success: no issues found in 34 source files`
- **`uv run --no-sync pytest --cov=app -v` (`careerpilot_test` PostgreSQL 18.7):**
  `TOTAL 1162 81 93%` — **`42 passed in 16.26s`** (`0` failed, `0` skipped; includes `test_alembic_0002_roundtrip_and_zero_metadata_drift`, `test_candidate_provenance_and_verification_constraints`, `test_resume_master_guard_file_bounds_and_provenance_nullification`, `test_initial_candidate_profile_seed_is_idempotent_and_unverified`, and all 37 Phase 0 tests).
- **Independent Reviews (`P1-02`):** `qa-engineer` `STEP G` -> `PASS`; `security-reviewer` -> `SECURITY APPROVED`.


### 9. `P1-02` Precision Revision — Forward Migration `0003_candidate_seed_precision` & Seed Alignment (`ADR-009`)
- **Alembic `0003` Live PostgreSQL 18 Round-Trip & Drift Check (`backend/`):**
  - `uv run --no-sync alembic upgrade head`: `Running upgrade 0002_candidate_and_resume_schema -> 0003_candidate_seed_precision, Align candidate profile/education nullability & expected graduation precision (ADR-009).`
  - `uv run --no-sync alembic check`: `No new upgrade operations detected.`
  - `uv run --no-sync alembic downgrade 0002_candidate_and_resume_schema`: clean rollback to `0002`.
  - `uv run --no-sync alembic upgrade head` -> `alembic check`: `No new upgrade operations detected.`
- **`uv run --no-sync ruff check app tests alembic` & `--select S`:** `All checks passed!`
- **`uv run --no-sync mypy app`:** `Success: no issues found in 34 source files`
- **`uv run --no-sync pytest --cov=app -v` (`careerpilot_test` PostgreSQL 18.7):**
  `TOTAL 1164 81 93%` — **`42 passed in 30.28s`** (`0` failed, `0` skipped; verifies `0003` -> `0002` -> `0001` -> `head` round-trip, nullable `email` & `active_backlogs`, `expected_graduation_month`/`year` CHECK bounds, and precision-faithful `SYSTEM_SEEDED` baseline).
- **Independent Re-Reviews (`P1-02` Revision):** `qa-engineer` -> `PASS`; `security-reviewer` -> `SECURITY APPROVED`.


### 10. `P1-02` Final Migration-Safety Acceptance — Populated-DB Fail-Closed Downgrade Guard (`0003`)
- **GitHub Actions CI Run (`a37f3e6`):** Run `46491000113` (`completed success` across `Backend` & `Frontend` jobs, `https://github.com/Harshit24Soni/CareerPilot-AI/actions/runs/46491000113`).
- **`uv run --no-sync ruff check app tests alembic` & `--select S`:** `All checks passed!`
- **`uv run --no-sync mypy app`:** `Success: no issues found in 34 source files`
- **`uv run --no-sync alembic upgrade head` + `alembic check`:** `No new upgrade operations detected.`
- **`uv run --no-sync pytest --cov=app -v` (`careerpilot_test` PostgreSQL 18.7):**
  `TOTAL 1164 81 93%` — **`44 passed in 30.20s`** (`0` failed, `0` skipped; includes `test_0003_downgrade_fails_closed_on_populated_nulls_without_data_loss` verifying `NonLosslessDowngradeError` preserves `email=NULL`, `active_backlogs=NULL`, and `expected_graduation_month=6`/`year=2027` at `0003`, and `test_0003_downgrade_protects_expected_graduation_precision_when_email_and_backlogs_set`).
- **Independent Reviews:** `qa-engineer` -> `PASS`; `security-reviewer` -> `SECURITY APPROVED`.


### 11. `P1-03` & `P1-04` — Parallel Branch & Integrated PostgreSQL 18 Verification (`main`)
- **Isolated Branch PG 18 Runs (Prior to Merge):**
  - `feat/P1-03-candidate-api` (`e89417d`): `ruff check`, `ruff check --select S` (`All checks passed!`), `mypy app` (`38 source files`, `0` issues), `pytest tests/unit/test_candidate_service.py tests/integration/test_candidate_api.py -v` -> **`65 passed in 16.44s`** (`0` failed, `0` skipped).
  - `feat/P1-04-resume-ingestion` (`7e09126`): `ruff check`, `ruff check --select S` (`All checks passed!`), `mypy app` (`39 source files`, `0` issues), `pytest tests/unit/test_resume_storage.py tests/integration/test_resume_upload_and_versions.py -v` -> **`14 passed in 18.93s`** (`0` failed, `0` skipped).
- **Integrated `main` Verification (After Merging Both Branches + Wiring `app/main.py` + `tests/conftest.py`):**
  - `uv run --no-sync ruff check app tests alembic`: `All checks passed!`
  - `uv run --no-sync ruff check --select S app tests alembic`: `All checks passed!`
  - `uv run --no-sync mypy app`: `Success: no issues found in 43 source files`
  - `uv run --no-sync alembic upgrade head` + `uv run --no-sync alembic check`: `No new upgrade operations detected.`
  - `uv run --no-sync pytest --cov=app -v` (`careerpilot_test` PostgreSQL 18.7):
    `TOTAL 2937 407 86%` — **`123 passed in 91.38s`** (`0` failed, `0` skipped).
  - OpenAPI Export: [API_DOCUMENTATION.md](API_DOCUMENTATION.md) regenerated from `app.main.app.openapi()` (`34` paths).
- **Frontend Regression (`frontend/`):**
  - `npm run typecheck` (`tsc --noEmit`): `exit 0`
  - `npm run lint` (`eslint .`): `exit 0`
  - `npm test` (`vitest run`): `Test Files 6 passed (6)`, `Tests 30 passed (30)` (`0` skipped)
  - `npm run build` (`vite build`): `✓ built in 29.77s` (`dist/assets/index-FmRBALpv.js 259.38 kB`).
- **GitHub Actions CI & Independent Sign-Offs (`5cc53383e7dcdae7700dc9d726747d2c4d1b55b0`):**
  - **GitHub Actions Run `47623109917`:** `status=completed`, `conclusion=success` (`Backend (Lint, Typecheck, Migrate, Pytest)`: `completed/success`; `Frontend (Typecheck, Lint, Test, Build)`: `completed/success`).
  - **Independent QA Verdict:** `PASS` (unconditional).
  - **Independent Security Verdict:** `SECURITY APPROVED`.
  - **Formal Acceptance:** Product Owner formally accepted `P1-03` & `P1-04` on `5cc53383e7dcdae7700dc9d726747d2c4d1b55b0`; paused prior to `P1-05`/`P1-06`.
