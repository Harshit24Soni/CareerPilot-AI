# CAREERPILOT AI — SECURITY & PRIVACY BASELINE

**Owner:** `security-reviewer`  
**Last Updated:** 2026-11-30  
**Phase 0 Security Status:** **SECURITY APPROVED** (`0` unresolved Critical or High vulnerabilities)

---

## Part A — Implemented & Verified Controls (Phase 0 Baseline)

### 1. Secrets Hygiene & Repository Controls
- **`.gitignore`:** Blocks `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `*.crt`, `secrets/`, `.venv/`, `frontend/node_modules/`, `uploads/`, `storage/`, `backend/uploads/`, `backend/storage/`, `data/candidate/`, `*.sql` (except `infra/postgres/init.sql`), `*.dump`, `*.db`, and `.worktrees/`.
- **Production Secret Guard (`backend/app/core/config.py`):** `_validate_auth_secrets` rejects empty/whitespace `API_AUTH_TOKEN` and `SESSION_SECRET` in all environments and rejects dev placeholders or `< 32`-character secrets when `APP_ENV=production`.
- **CI Permissions (`.github/workflows/ci.yml`):** Scoped to `permissions: contents: read` with ephemeral CI-only test credentials.

### 2. Authentication, Session & Transport Security
- **Single-User Auth (`backend/app/core/security.py`, `auth_router.py`):** Implements constant-time (`hmac.compare_digest`) `Authorization: Bearer <token>` verification and HMAC-SHA256 signed `cp_session` cookies (`HttpOnly=True`, `SameSite="lax"`, `Path="/"`, `Secure=True` in `production`, `cp_` prefix & TTL validated).
- **Implemented Protected Endpoint:** `GET /api/v1/settings` (`backend/app/core/settings_router.py`) enforces `Depends(require_auth)` (`401` RFC 7807 + `WWW-Authenticate: Bearer`).
- **CORS & Chrome PNA:** Wildcard `*` in `ALLOWED_ORIGINS` is forbidden; `Access-Control-Allow-Private-Network: true` is returned only when `Origin` is in `ALLOWED_ORIGINS`. Swagger `/docs` and `/redoc` are disabled in `production`.

### 3. Implemented Input, Sanitization & Error Helpers
- **Storage & URL Helpers (`backend/app/core/security.py`):** `resolve_safe_storage_path()` (rejects empty/null-byte paths, absolute/drive/rooted paths, `..` traversal parts, and symlink escapes outside `STORAGE_ROOT`) and `validate_http_url()` (strictly allows `http://` and `https://`) are implemented and unit-tested.
- **Frontend Sanitization (`frontend/src/lib/sanitize.ts`):** `sanitizeHtml()` (`DOMPurify` strict tag/attribute allowlist, disables `data-*`, enforces `target="_blank" rel="noopener noreferrer"`) and `sanitizeExternalUrl()` (`http:`/`https:` only) are implemented and unit-tested.
- **Error & Log Sanitization (`exceptions.py`, `logging.py`):** Returns RFC 7807 `application/problem+json` without raw validation `input` values, masks `5xx` internals when `DEBUG=false`, and scrubs PostgreSQL DSN passwords and secret keys from structured logs.

### 4. Phase 0 Dependency & Static Scan Results
- **Backend Static Security (`uv run --no-sync ruff check --select S app tests alembic`):** `All checks passed!` (`0` findings).
- **Backend Dependency Audit (`uvx pip-audit`):** `No known vulnerabilities found` (`0` vulnerabilities across 45 installed packages).
- **Frontend Production Dependency Audit (`npm audit --omit=dev --audit-level=high`):** `0` High or Critical vulnerabilities (`2` moderate in `react-router` 6.x SSR hydration / open-redirect bypass; client-only Vite SPA unaffected, `react-router-dom` v7 upgrade tracked for Phase 5).
- **Frontend Dev Dependency Audit (`npm audit`):** `tinypool <=2.1.1` / `esbuild <=0.24.2` inside `vitest@2.1.9` / `vite@5.4.21` (dev/test runner tooling only; not included in production `dist/`).

---

## Part B — Planned Architectural Security Controls (Locked in Contracts; Not Yet Implemented)

The following controls are locked in `docs/DATABASE_SCHEMA.md` and `docs/API_DESIGN.md` and will be implemented and independently audited in their respective phases:

- **Phase 1 (Candidate Profile & Resume Ingestion — Reconciled in `P1-01` / `ADR-008`):**
  - Protected `/api/v1/candidate/*` and `/api/v1/resumes/*` route enforcement (`Depends(require_auth)`).
  - Resume upload validation (`10 MiB` / `10,485,760`-byte bounded streaming cap, MIME + PDF/DOCX magic-byte verification, DOCX ZIP-bomb bounds: `<= 250` entries, `<= 25 MiB` total decompressed size, `<= 10 MiB` per entry, `<= 100:1` compression ratio), plus clean `422` / `FAILED` rejection of encrypted/password-protected PDFs (`is_encrypted`), OLE2 encrypted Office files (`\xD0\xCF\x11\xE0`), and malformed archives without leaking stack traces or document contents.
  - Private `STORAGE_ROOT` persistence using server-generated UUID filenames (`resumes/<candidate_id>/<uuid4>.<ext>`, never trusting `original_filename` as a path) via `resolve_safe_storage_path()`, zero static/public mounts, authenticated download headers (`Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`), and zero logging of raw bytes, `parsed_text`, `parsed_payload`, or candidate PII.
  - Master resume immutability & explicit confirmation: uploads always create `is_master=False`; designating even the initial master resume (or replacing an active master) requires explicit `POST /resumes/{id}/set-master` confirmation (`confirm_master_designation: true`) and `uq_resumes_single_active_master`. Deleting an active master returns `409 Conflict`; deleting a non-master soft-deletes the row, purges unreferenced physical bytes (`file_purged_at`), and keeps `source_resume_id` provenance and `audit_logs` intact.
  - Strict candidate provenance (`origin`: `SYSTEM_SEEDED` | `USER_ENTERED` | `RESUME_EXTRACTED` | `AI_SUGGESTED`) & verification separation: initial seeded values and resume-imported items start `is_verified=False`, resume import never overwrites `is_verified=True` records, and Gemini extraction requires `GEMINI_ENABLED=true` + `external_ai_consent=true` + explicit per-request `allow_external_ai=true`.
- **Phases 2–3 (Discovery, Eligibility, Matching & PPO):**
  - Server-side HTML sanitization (`description_html_sanitized`) and prompt-injection isolation for untrusted scraped job postings, SSRF-safe shared HTTP client, and `ai_analysis_runs` free-tier quota caps.
- **Phases 4–6 (Applications, Approval Gate & Audit):**
  - Protected `/api/v1/applications/*` and `/api/v1/audit/*` endpoints.
  - Database-enforced human approval gate: `uq_applications_candidate_job`, `ON DELETE RESTRICT` to append-only `user_approvals` (`snapshot_hash` + frozen `snapshot_payload`), and `ck_applications_approval_gate` (`CHECK (state NOT IN ('APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED') OR current_approval_id IS NOT NULL)`).
  - Architectural prohibition of automated form submission or CAPTCHA/auth bypassing in Playwright.
