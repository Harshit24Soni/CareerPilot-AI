# CAREERPILOT AI — SECURITY & PRIVACY BASELINE

**Owner:** `security-reviewer`  
**Last Updated:** 2026-11-30  
**Phase 0 Security Status:** **SECURITY APPROVED** (`0` unresolved Critical or High vulnerabilities)

---

## 1. Secrets Hygiene & Repository Controls
- **`.gitignore`:** Blocks `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `*.crt`, `secrets/`, `.venv/`, `frontend/node_modules/`, `uploads/`, `storage/`, `backend/uploads/`, `backend/storage/`, `data/candidate/`, `*.sql` (except `infra/postgres/init.sql`), `*.dump`, `*.db`, and `.worktrees/`.
- **Production Secret Guard (`backend/app/core/config.py`):** `_validate_auth_secrets` rejects empty/whitespace `API_AUTH_TOKEN` and `SESSION_SECRET` in all environments and rejects dev placeholders or `< 32`-character secrets when `APP_ENV=production`.
- **CI Permissions (`.github/workflows/ci.yml`):** Scoped to `permissions: contents: read` with ephemeral CI-only test tokens.

## 2. Authentication, Session & Transport Security
- **Single-User Auth (`backend/app/core/security.py`, `auth_router.py`):** Supports `Authorization: Bearer <token>` (`hmac.compare_digest`) and HMAC-SHA256 signed `cp_session` cookies (`HttpOnly=True`, `SameSite="lax"`, `Path="/"`, `Secure=True` in `production`, `cp_` prefix & TTL validated).
- **Protected Routes:** `/api/v1/candidate/*`, `/api/v1/resumes/*`, `/api/v1/applications/*`, `/api/v1/settings`, and `/api/v1/audit/*` enforce `Depends(require_auth)` (`401` RFC 7807 + `WWW-Authenticate: Bearer`).
- **CORS & Chrome PNA:** Wildcard `*` in `ALLOWED_ORIGINS` is forbidden; `Access-Control-Allow-Private-Network: true` is returned only when `Origin` is in `ALLOWED_ORIGINS`. Swagger `/docs` and `/redoc` are disabled in `production`.

## 3. Input Validation, XSS & Path Traversal Defenses
- **Path Traversal (`resolve_safe_storage_path`):** Rejects empty/null-byte paths, absolute/drive/rooted paths, `..` traversal parts, and symlink escapes outside `STORAGE_ROOT`.
- **URL Validation:** Both backend `validate_http_url()` and frontend `sanitizeExternalUrl()` strictly enforce `http://` and `https://` schemes (`javascript:`, `data:`, `file:` rejected).
- **HTML Sanitization (`frontend/src/lib/sanitize.ts`):** `sanitizeHtml()` uses `DOMPurify` with strict tag/attribute allowlists, disables `data-*` attributes, and enforces `target="_blank" rel="noopener noreferrer"`.
- **Error & Log Sanitization (`exceptions.py`, `logging.py`):** Returns RFC 7807 `application/problem+json` without raw validation `input` values, masks `5xx` internals when `DEBUG=false`, and scrubs PostgreSQL DSN passwords and secret keys from structured logs.

## 4. Human Approval Gate & Candidate Integrity (Locked DB Invariants)
- `docs/DATABASE_SCHEMA.md` locks `uq_applications_candidate_job`, `ON DELETE RESTRICT` to append-only `user_approvals` (`snapshot_hash` + frozen `snapshot_payload`), and `ck_applications_approval_gate` (`CHECK (state NOT IN ('APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED') OR current_approval_id IS NOT NULL)`).
- Playwright automation is architecturally prohibited from automated form submission.

## 5. Dependency & Static Scan Results (Phase 0 Baseline)
- **Backend Static Security (`uv run --no-sync ruff check --select S app tests alembic`):** `All checks passed!` (`0` findings).
- **Backend Dependency Audit (`uvx pip-audit`):** `No known vulnerabilities found` (`0` vulnerabilities across 45 installed packages).
- **Frontend Production Dependency Audit (`npm audit --omit=dev --audit-level=high`):** `0` High or Critical vulnerabilities (`2` moderate in `react-router` 6.x SSR hydration / open-redirect bypass; client-only Vite SPA unaffected, `react-router-dom` v7 upgrade tracked for Phase 5).
- **Frontend Dev Dependency Audit (`npm audit`):** `tinypool <=2.1.1` / `esbuild <=0.24.2` inside `vitest@2.1.9` / `vite@5.4.21` (dev/test runner tooling only; not included in production `dist/`).
