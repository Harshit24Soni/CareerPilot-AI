# CAREERPILOT AI — DEFECT LOG

**Owner:** `qa-engineer`  
**Severity Priority:** 1. Data corruption | 2. Security vulnerabilities | 3. Broken critical workflows | 4. Database integrity failures | 5. API failures | 6. UI defects | 7. Performance issues | 8. Cosmetic issues  
**Escalation Rule:** Maximum **3** automatic correction rounds (`Round 1/3` .. `Round 3/3`) per task before flipping status to `BLOCKED`/`FAILED` and escalating to the Human Product Owner.

| Issue ID | Task ID | Branch | Severity | Round (1/3..3/3) | Reproduction Steps | Expected Behavior | Actual Behavior | Error Logs | Responsible Agent | Fix Status | Verification Result | Escalation Triggered (Y/N) |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `DEF-001` | `P0-04` | `feat/P0-04-backend-core` | 2 (Security) | `Round 2/3` | Instantiate `Settings(app_env="production")` with default `API_AUTH_TOKEN` / `SESSION_SECRET` or empty `SESSION_SECRET`. | `Settings` rejects dev defaults, empty strings, and `< 32`-char secrets in production. | `Settings` accepted dev defaults and empty `SESSION_SECRET`. | Reported by `security-reviewer` on `149e741`. | `backend-engineer` | `FIXED` (`be73e7f`) | `SECURITY APPROVED` + `test_settings_production_secret_requirements` / `test_settings_rejects_empty_or_whitespace_secrets` passed (`33/33`). | `N` |
| `DEF-002` | `P0-07` | `main` | 5 (API failure on Windows non-reload Uvicorn) | `Round 1/3` | Start `uvicorn app.main:app` without `--reload` on Windows and call `GET /api/v1/health/ready` against live PostgreSQL 18. | Returns `200 OK` (`status="ready"`). | Returned `503 Service Unavailable` because `uvicorn` defaults to `ProactorEventLoop` on Windows (`use_subprocess=False`), incompatible with `psycopg` v3 async. | `503 {"status":"degraded","checks":{"database":{"status":"error","latency_ms":0.6,"detail":"Database unavailable (InterfaceError)."}}}` | `coordinator` / `backend-engineer` | `FIXED` (`backend/app/__main__.py`, `scripts/dev.ps1`, `docs/DEPLOYMENT.md`) | Live probe `uv run --no-sync python -m app --port 8019` returned `200 ready` + `401`/`200` auth flow verified. | `N` |

### Open Informational Notes (Non-Blocking)
- `npm audit --omit=dev` (frontend production dependencies) reports `2` moderate vulnerabilities in `react-router` (`react-router-dom@^6.28.0` -> `7.18.7` major upgrade, CVE-2025-68470 / GHSA-337j-9hxr-rhxg SSR hydration — CareerPilot AI is a client-only Vite SPA without React Router SSR hydration, and `sanitizeExternalUrl` guards external URLs; upgrade tracked for Phase 5).
- `npm audit` (devDependencies only) reports `tinypool <=2.1.1` / `esbuild <=0.24.2` inside `vitest@2.1.9` / `vite@5.4.21` (dev-only tooling, not shipped in `dist/`).
