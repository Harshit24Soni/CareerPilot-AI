# CAREERPILOT AI — ZERO-COST DEPLOYMENT & INFRASTRUCTURE GUIDE

**Owner:** `devops-engineer`  
**Last Updated:** 2026-11-27

CareerPilot AI is designed to run on **$0 infrastructure**: local Docker/Windows PostgreSQL 18 + local FastAPI + local Vite (primary mode), with optional free-tier cloud deployment on **Supabase Free**, **Vercel Hobby**, and **GitHub Actions**.

---

## 1. Local Environment Setup (Default: Docker PostgreSQL 18)

### 1.1 Environment File
Copy `.env.example` to `.env` at the repository root:

```powershell
Copy-Item .env.example .env
```

Do **not** commit `.env` or real credentials. Generate strong random values for `API_AUTH_TOKEN` and `SESSION_SECRET` before exposing the backend beyond `localhost`:

```powershell
Set-Location backend
uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
```

> **Windows Python Hygiene:** Always run backend commands via `uv run` or `.\scripts\dev.ps1` so `WindowsApps\python.exe` does not shadow Python 3.11.3.

### 1.2 PostgreSQL 18 via Docker Compose (Default)
`infra/docker-compose.yml` pins PostgreSQL to **`postgres:18-alpine`** with three PostgreSQL 18 / Windows-specific safeguards:
1. **PG 18 Volume Layout:** Mounts persistent volume `postgres_data` at `/var/lib/postgresql` (required by PostgreSQL 18 Docker images; do **not** mount `/var/lib/postgresql/data`).
2. **Port Collision Avoidance:** Maps host port `${POSTGRES_PORT:-5433}:5432` so it never collides with a locally installed Windows PostgreSQL 18 instance listening on `5432`.
3. **Isolated Test Database:** Mounts `infra/postgres/init.sql` at `/docker-entrypoint-initdb.d/init.sql:ro`, automatically creating `careerpilot_test` alongside `careerpilot` on first initialization.

Start and verify PostgreSQL 18:

```powershell
.\scripts\dev.ps1 -Task db-up
docker exec -it careerpilot-postgres psql -U careerpilot -d careerpilot -c "SELECT version();"
docker exec -it careerpilot-postgres psql -U careerpilot -l
```

Stop PostgreSQL 18:

```powershell
.\scripts\dev.ps1 -Task db-down
```

### 1.3 Running Backend, Migrations, Frontend & Tests
```powershell
.\scripts\dev.ps1 -Task migrate        # uv run alembic upgrade head
.\scripts\dev.ps1 -Task backend        # uv run uvicorn app.main:app --reload --loop asyncio:SelectorEventLoop (127.0.0.1:8000)
.\scripts\dev.ps1 -Task frontend       # npm run dev (localhost:5173)
.\scripts\dev.ps1 -Task test-backend   # uv run pytest (targets TEST_DATABASE_URL *_test)
.\scripts\dev.ps1 -Task test-frontend  # npm test
```

> **Windows Uvicorn Note:** `psycopg` v3 async requires `SelectorEventLoop` on Windows. Always start FastAPI via `.\scripts\dev.ps1 -Task backend`, `uv run python -m app`, or `uvicorn app.main:app --loop asyncio:SelectorEventLoop`.

---

## 2. Local Windows PostgreSQL 18 Fallback (Without Docker)

If Docker Desktop is stopped or unavailable, use the local Windows PostgreSQL 18 service (`psql.exe` at `C:\Program Files\PostgreSQL\18\bin\psql.exe`, port `5432`).

1. **Create dev and isolated test databases:**
   ```powershell
   & "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h localhost -p 5432 -c "CREATE DATABASE careerpilot;"
   & "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h localhost -p 5432 -c "CREATE DATABASE careerpilot_test;"
   & "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h localhost -p 5432 -d careerpilot -c "SELECT version();"
   ```
2. **Update `.env`** to use the local port `5432` URLs:
   ```ini
   DATABASE_URL=postgresql+psycopg://postgres:<your_local_pg18_password>@localhost:5432/careerpilot
   TEST_DATABASE_URL=postgresql+psycopg://postgres:<your_local_pg18_password>@localhost:5432/careerpilot_test
   ```
3. Run `.\scripts\dev.ps1 -Task migrate` and `.\scripts\dev.ps1 -Task test-backend`.

> **Safety Rule:** `TEST_DATABASE_URL` must always point to a database name ending in `_test` (`careerpilot_test`). Never run destructive tests or `alembic downgrade` against the primary `careerpilot` database.

---

## 3. Supabase Free Tier (Optional Cloud PostgreSQL)

### 3.1 IPv4 / Supavisor Pooler (`:6543` vs `:5432`)
On Supabase Free, the **direct database hostname** (`db.<project-ref>.supabase.co:5432`) resolves over **IPv6 only** (dedicated IPv4 is a paid add-on). On IPv4-only environments (most local Windows networks and GitHub Actions `ubuntu-latest` runners), use the **Supavisor IPv4 pooler**:

| Pooler Mode | Port | Behavior & Prepared Statements | CareerPilot Usage |
| :--- | :--- | :--- | :--- |
| **Transaction Pooler** | `:6543` | Multiplexes connections per transaction; **prepared statements disabled** (`statement_cache_size=0` / `prepare_threshold=None` in `psycopg` v3). | **FastAPI runtime (`DATABASE_URL`)** |
| **Session Pooler** | `:5432` | Preserves session state, prepared statements, and session-level `pg_advisory_lock`. | **Alembic migrations & advisory locks** |

Both modes require TLS (`?sslmode=require`, normalized consistently across async FastAPI and sync Alembic in `backend/app/core/database.py`).

Example Supavisor connection strings:

```ini
# FastAPI runtime (Transaction pooler :6543)
DATABASE_URL=postgresql+psycopg://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require

# Alembic migrations (Session pooler :5432)
ALEMBIC_DATABASE_URL=postgresql+psycopg://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
```

### 3.2 Free-Tier Quota & Operations Caveats
- **500 MB Database Storage Limit:** Avoid storing large raw HTML pages or unbounded scrape payloads in PostgreSQL; store concise extracted fields/citations and prune stale logs (`automation_errors`, `ai_analysis_runs`, expired job snapshots).
- **1 GB File Storage Limit:** Keep uploaded/generated resumes local by default (`uploads/`, `storage/`), or enforce retention caps if using Supabase Storage.
- **7-Day Inactivity Auto-Pause:** Supabase Free projects pause automatically after 7 consecutive days with no database traffic. Resume the project in the Supabase dashboard before running scheduled discovery or demos.

---

## 4. Vercel Hobby Frontend Hosting & Local FastAPI Limitations

CareerPilot AI's primary zero-cost runtime is **local Vite (`http://localhost:5173`) + local FastAPI (`http://localhost:8000`)**, where Vite proxies `/api` requests directly to FastAPI with zero CORS or TLS friction.

If you deploy the React SPA to **Vercel Hobby** (`https://<app>.vercel.app`, using `frontend/vercel.json` SPA fallback rewrites), note two browser/network constraints:
1. **Remote Accessibility:** A static SPA hosted on Vercel cannot reach `http://127.0.0.1:8000` on your personal laptop from another device or external network.
2. **Chrome Private Network Access (PNA) & Mixed Content:** Modern browsers block `https://` origins (Vercel) from making `fetch()` calls to `http://localhost` or private LAN IPs unless the local endpoint is served over HTTPS and explicitly returns PNA preflight headers (`Access-Control-Allow-Private-Network: true`).

**Supported Vercel Hobby Topologies:**
- **Option A (Recommended for Zero Cost):** Keep frontend + backend local (`localhost:5173` → `localhost:8000`) for daily personal use.
- **Option B (Hosted/Tunneled HTTPS Backend):** Expose FastAPI over an HTTPS tunnel (e.g., Cloudflare Tunnel or Tailscale Funnel) or free-tier HTTPS host, set `VITE_API_BASE_URL` on Vercel to the `https://` backend URL, set `ALLOWED_ORIGINS=https://<app>.vercel.app`, and enforce non-empty `API_AUTH_TOKEN` + `SESSION_SECRET` (`DEBUG=false`).

---

## 5. GitHub Actions CI/CD & Free-Tier Quota Rules

- **Private Repository Quota:** GitHub Actions Free provides **2,000 runner minutes/month** on private repositories (standard `ubuntu-latest` 1× multiplier; Windows/macOS runners consume 2×–10× minutes). Public repositories have unlimited standard runner minutes.
- **CI Workflow Budget (`ubuntu-latest`):**
  - Pin service container to `postgres:18-alpine` with `pg_isready` healthcheck and `careerpilot_test` DB.
  - Use `astral-sh/setup-uv` with dependency caching and keep backend/frontend checks (`ruff`, `mypy`, `pytest`, `tsc`, `eslint`, `vitest`, `vite build`) under **3 minutes per run**.
  - Defer heavy Playwright E2E runs to Phase 4+ and selective triggers (`pull_request` / `workflow_dispatch`) to conserve minutes.
- **Discovery Scheduling vs. Quota:**
  - Running a 30-minute discovery cron in GitHub Actions (`48 runs/day × 30 days = 1,440 runs/month`) would consume ~2,880+ minutes/month and **exhaust the 2,000-minute private repo quota**, and GHA runners cannot connect to local Docker PostgreSQL (`localhost:5433`).
  - **Primary Scheduler:** Use the embedded local `APScheduler` (`ENABLE_EMBEDDED_SCHEDULER=true`) for 30-minute local discovery cycles.
  - **Optional Cloud Cron:** If running GitHub Actions scheduled discovery against Supabase Free, restrict cadence to low-frequency intervals (e.g., every 4–6 hours) or `workflow_dispatch`, set `ENABLE_EMBEDDED_SCHEDULER=false`, and rely on PostgreSQL advisory locks + `automation_runs` partial unique index to prevent overlapping runs.
