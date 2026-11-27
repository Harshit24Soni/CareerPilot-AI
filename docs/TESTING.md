# CAREERPILOT AI — TESTING STRATEGY & RULES

**Owner:** `qa-engineer`  
**Last Updated:** 2026-11-27

## 1. Non-Negotiable Testing Rules
1. **Actual Execution Only:** Never mark any task or feature complete from code inspection alone. Every pass claim requires exact command outputs recorded in [TEST_REPORT.md](TEST_REPORT.md).
2. **Database Isolation:** All destructive, migration (`upgrade`/`downgrade`), and integration tests MUST target `TEST_DATABASE_URL` pointing to a `*_test` database (`careerpilot_test`). `backend/tests/conftest.py` must abort if the target DB name does not end with `_test`.
3. **Zero External Mutations & Zero Real Applications:** Automated tests must block outbound HTTP requests to real ATS/job boards and LLM APIs by default (using deterministic fixtures/mocks) and must **never** submit real job applications.
4. **Windows Python Hygiene:** Always execute backend tests via `uv run pytest ...` inside `backend/` to prevent `WindowsApps\python.exe` PATH shadowing.

## 2. Test Pyramid by Phase
- **Phase 0:**
  - Git ignore & secret hygiene checks (`git check-ignore -v`).
  - PostgreSQL 18 connectivity & version check (`SELECT version();`).
  - Backend: `uv run ruff check`, `uv run mypy app`, `uv run pytest --cov=app` (config, SSL normalization, pagination, RFC 7807 `DEBUG=false` masking, single-user auth `401`/`200`, CORS, `/health/ready` `200`/`503`, Alembic `upgrade` -> `downgrade` -> `upgrade` + `alembic check`, DB partial lock constraints).
  - Frontend: `npm run typecheck`, `npm run lint`, `npm test` (Vitest + React Testing Library for routes, health states, `ErrorBoundary`, DOMPurify/`javascript:` URL rejection), `npm run build`.
  - Integrated Phase 0 Gate (`P0-07`): Live FastAPI + PostgreSQL 18 `/api/v1/health/ready` verification + security dependency/static scans.
- **Phases 1–6:** Adapter contract tests (mocked HTTP), dedup/expiration tests, deterministic eligibility & scoring tests, PPO citation tests, factual resume verification tests, approval-gate negative tests, and Playwright E2E workflows (Phases 4–6).
