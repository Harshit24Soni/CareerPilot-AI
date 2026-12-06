# CAREERPILOT AI — SECURITY & PRIVACY BASELINE

**Owner:** `security-reviewer`  
**Last Updated:** 2026-12-06  
**Verified Security Status (`Phase 0` + `P1-01`–`P1-04`):** **SECURITY APPROVED** (`0` unresolved Critical or High vulnerabilities)

---

## Part A — Implemented & Verified Controls (Phase 0 Baseline)

### 1. Secrets Hygiene & Repository Controls
- **`.gitignore`:** Blocks `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `*.crt`, `secrets/`, `.venv/`, `frontend/node_modules/`, `uploads/`, `storage/`, `backend/uploads/`, `backend/storage/`, `data/candidate/`, `*.sql` (except `infra/postgres/init.sql`), `*.dump`, `*.db`, and `.worktrees/`.
- **Production Secret Guard (`backend/app/core/config.py`):** `_validate_auth_secrets` rejects empty/whitespace `API_AUTH_TOKEN` and `SESSION_SECRET` in all environments and rejects dev placeholders or `< 32`-character secrets when `APP_ENV=production`.
- **CI Permissions (`.github/workflows/ci.yml`):** Scoped to `permissions: contents: read` with ephemeral CI-only test credentials.

### 2. Authentication, Session & Transport Security
- **Single-User Auth (`backend/app/core/security.py`, `auth_router.py`):** Implements constant-time (`hmac.compare_digest`) `Authorization: Bearer <token>` verification and HMAC-SHA256 signed `cp_session` cookies (`HttpOnly=True`, `SameSite="lax"`, `Path="/"`, `Secure=True` in `production`, `cp_` prefix & TTL validated).
- **Implemented Protected Endpoints:**
  - `GET /api/v1/settings` (`backend/app/core/settings_router.py`) enforces `Depends(require_auth)` (`401` RFC 7807 + `WWW-Authenticate: Bearer`).
  - `/api/v1/candidate/*` (`backend/app/modules/candidate/router.py`) and `/api/v1/resumes/*` (`backend/app/modules/resume/router.py`) enforce `Depends(require_auth)` (`401`) AND `principal.actor == ACTOR_CANDIDATE` (`403` RBAC), strictly scoping all reads/writes to the active owned `candidate_id` (`404` for unowned IDs).
- **Implemented Candidate Provenance & Verification Integrity (`P1-02`/`P1-03`):**
  - Request DTOs (`extra="forbid"`) reject mass assignment of `is_verified`, `verified_at`, `origin`, or `source_resume_id`; unknown fields remain `NULL`.
  - Editing verified fields resets `is_verified=False, verified_at=None` cleanly; `AuditLog` snapshots mask `email`/`phone` (`"[REDACTED]"`).
- **Implemented Private Resume Storage, ZIP-Bomb/Encryption Protection & Lifecycle (`P1-04`):**
  - `storage.py` enforces bounded `10 MiB` streaming (`413`), `0`-byte rejection (`422`), extension/MIME/`%PDF-`/`PK\x03\x04`/OLE2 magic-byte checks, encrypted PDF (`PdfReader.is_encrypted`) rejection, DOCX ZIP-bomb & Zip-Slip guards (`<= 250` entries, `<= 10 MiB`/entry & `<= 25 MiB` total actual decompressed bytes, `<= 100:1` ratio above `1 MiB`, no `..`/symlink entries, `[Content_Types].xml` + `word/document.xml`), and sanitized `422` errors.
  - Private UUID4 persistence (`resumes/<candidate_id>/<uuid4><ext>`) via `resolve_safe_storage_path()` outside static mounts, `file_path` omitted from API DTOs, downloads guarded with `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, and `Cache-Control: private, no-store`, zero PII/content logging, `upload` always `is_master=False`, explicit `set-master` confirmation, `409` on deleting active master, and unreferenced physical purge (`file_purged_at`) preserving soft-deleted DB provenance rows.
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

- **Phase 1 Remaining (Extraction, AI Consent & UI — `P1-05`–`P1-08`):**
  - Gemini enrichment external-AI 3-gate consent (`GEMINI_ENABLED=true` + `external_ai_consent=true` + `allow_external_ai=true`), strict grounding of `import-resume/{resume_id}` against `parsed_text`, never overwriting `is_verified=True` candidate records, and frontend UI verification/download handling (`/profile`, `/resume-studio`).
- **Phases 2–3 (Discovery, Eligibility, Matching & PPO):**
  - Server-side HTML sanitization (`description_html_sanitized`) and prompt-injection isolation for untrusted scraped job postings, SSRF-safe shared HTTP client, and `ai_analysis_runs` free-tier quota caps.
- **Phases 4–6 (Applications, Approval Gate & Audit):**
  - Protected `/api/v1/applications/*` and `/api/v1/audit/*` endpoints.
  - Database-enforced human approval gate: `uq_applications_candidate_job`, `ON DELETE RESTRICT` to append-only `user_approvals` (`snapshot_hash` + frozen `snapshot_payload`), and `ck_applications_approval_gate` (`CHECK (state NOT IN ('APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED') OR current_approval_id IS NOT NULL)`).
  - Architectural prohibition of automated form submission or CAPTCHA/auth bypassing in Playwright.
