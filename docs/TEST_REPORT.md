# CAREERPILOT AI — TEST REPORT

**Owner:** `qa-engineer`  
**Rule:** Record verbatim execution results only (commit SHA, branch, exact command, pass/fail/skip counts, coverage %, and raw summary output). No fabricated or extrapolated metrics.

## Recorded Test Runs

### 1. `P0-01` — `.gitignore` Secret & Artifact Exclusion Verification
- **Branch:** `main`
- **Command:** `git check-ignore -v .env .env.local .venv/ backend/__pycache__/ frontend/node_modules/ frontend/playwright-report/ uploads/resume.pdf backend/storage/doc.docx backup.sql secret.pem; git check-ignore -v .env.example infra/postgres/init.sql`
- **Result:** Passed (exit code `0`)
- **Output Summary:** All sensitive/env/venv/node_modules/upload/dump paths ignored; `.env.example` and `infra/postgres/init.sql` explicitly permitted.

### 2. `P0-03` — Infra Config & Script Validation (`c05d5a0`, merged `d9f031d`)
- **Commands:** `docker-compose -f infra/docker-compose.yml config` (exit `0`), `[System.Management.Automation.Language.Parser]::ParseFile` on `scripts/dev.ps1` (`PARSE_OK (0 errors)`)
- **Blocked Check:** `docker-compose -f infra/docker-compose.yml up -d` failed (`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified` — Docker Desktop not running).

### 3. `P0-04` — Backend Core QA & Security Verification (`be73e7f`, merged `34e2fbf`)
- **`uv run --no-sync ruff check app tests`:** `All checks passed!`
- **`uv run --no-sync mypy app`:** `Success: no issues found in 27 source files`
- **`uv run --no-sync pytest --cov=app -v`:** `33 passed in 12.66s` (`0` skipped, `88%` total coverage across `688` statements).

### 4. `P0-06` — Frontend React 18 Shell QA Verification (`0d15afc`, merged into `main`)
- **`npm run typecheck` (`tsc --noEmit`):** exit `0`
- **`npm run lint` (`eslint .`):** exit `0`
- **`npm test` (`vitest run`):** `Test Files 6 passed (6)`, `Tests 30 passed (30)` (`0` skipped)
- **`npm run build` (`tsc --noEmit && vite build`):** `dist/index.html` (`0.48 kB`), CSS (`16.47 kB`), JS (`259.38 kB`), `✓ built in 42.72s`

### 5. `P0-05` — Core Models & Alembic `0001` Pre-Live-DB Verification (`6fbcc03` on `feat/P0-05-core-alembic`)
- **`uv run --no-sync ruff check app tests alembic`:** `All checks passed!`
- **`uv run --no-sync mypy app`:** `Success: no issues found in 30 source files`
- **`uv run --no-sync pytest --cov=app`:** `1 failed, 34 passed, 2 errors in 60.48s` (`92%` coverage). All 34 non-DB checks passed; the 3 live PostgreSQL 18 tests (`test_alembic_roundtrip_and_zero_metadata_drift`, `test_automation_runs_concurrency_guard_and_check_constraints`, `test_settings_errors_and_notifications_constraints`) failed/errored with `psycopg.errors.ConnectionTimeout` on `localhost:5433` because PostgreSQL 18 is not yet running.
