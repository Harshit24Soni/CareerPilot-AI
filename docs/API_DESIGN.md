# CAREERPILOT AI — `/api/v1` REST API CONTRACT SPECIFICATION

**Status:** Locked Contract (Updated in P1-01 via ADR-007 / ADR-008)  
**Framework:** FastAPI + Pydantic v2 (`backend/app/main.py`, `backend/app/modules/*/schemas.py`)  
**Base Prefix:** `/api/v1`  
**Media Type:** `application/json` (errors: `application/problem+json`)

---

## 1. Global API Conventions

### 1.1 Canonical Pagination Envelope (`PaginatedResponse<T>`)
Every paginated collection endpoint MUST return the exact envelope below:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20,
  "total_pages": 0
}
```

| Field | Type | Constraints / Semantics |
| :--- | :--- | :--- |
| `items` | `list[T]` | Records for the requested slice |
| `total` | `int` (`>= 0`) | Total matching records across all pages |
| `page` | `int` (`>= 1`) | 1-indexed current page |
| `page_size` | `int` (`1..100`) | Applied page size |
| `total_pages` | `int` (`>= 0`) | `0` when `total == 0`, else `ceil(total / page_size)` |

**Standard List Query Parameters:**
- `page: int = 1` (`ge=1`)
- `page_size: int = 20` (`ge=1, le=100`)
- `sort_by: str | None = None` *(strictly validated against a per-endpoint allowlist; unknown values return `422`)*
- `sort_order: Literal["asc", "desc"] = "desc"`

### 1.2 Single RFC 7807 Sanitized Error Envelope (`ProblemDetail`)
Every `4xx` and `5xx` API error MUST use `Content-Type: application/problem+json` and conform to:

```json
{
  "type": "https://careerpilot.local/errors/validation-error",
  "title": "Validation Error",
  "status": 422,
  "detail": "One or more request fields failed validation.",
  "errors": [
    {
      "field": "body.snapshot_hash",
      "code": "missing",
      "message": "Field required"
    }
  ],
  "request_id": "req_01JXYZ..."
}
```

| Field | Type | Rules |
| :--- | :--- | :--- |
| `type` | `str` | Stable URI identifier (e.g., `.../unauthorized`, `.../forbidden`, `.../not-found`, `.../conflict`, `.../validation-error`, `.../approval-required`, `.../service-unavailable`, `.../internal-error`) |
| `title` | `str` | Short human-readable summary |
| `status` | `int` | HTTP status code matching response status |
| `detail` | `str` | Safe, sanitized explanation. When `DEBUG=false`, `500` responses MUST NOT expose tracebacks, SQL text, env vars, or filesystem paths. |
| `errors` | `list[ErrorItem]` | Field-level details (empty `[]` for non-validation errors) |
| `request_id` | `str` | Echoes/generates `X-Request-ID` header for log correlation |

### 1.3 Common Security & Transport Rules
- **URL Validation:** All external URLs (`github_url`, `portfolio_url`, `linkedin_url`, `careers_url`, `url`) accept only `http://` or `https://` schemes (`javascript:`, `data:`, `file:` rejected with `422`).
- **Untrusted HTML/Text:** External job descriptions are sanitized server-side before persistence (`description_html_sanitized`) and treated as untrusted data in responses.
- **CORS & Chrome Private Network Access (PNA):**
  - `ALLOWED_ORIGINS` is an explicit allowlist (never `*` when `allow_credentials=true`).
  - `Access-Control-Allow-Credentials: true`, Methods: `GET, POST, PUT, PATCH, DELETE, OPTIONS`, Headers: `Authorization, Content-Type, X-Request-ID`.
  - When an `OPTIONS` preflight includes `Access-Control-Request-Private-Network: true` and `Origin` is in `ALLOWED_ORIGINS`, the server returns `Access-Control-Allow-Private-Network: true`.

---

## 2. Single-User Authentication & Protected Document Contract

### 2.1 Authentication Mechanisms (`core/security.py`)
CareerPilot AI is a single-user platform supporting two interchangeable credential transports over the same verification dependency (`require_auth`):
1. **Bearer Token Header:** `Authorization: Bearer <token>` (used by CLI scripts, API clients, automated tests, and token-authenticated SPAs). The token may be the configured pre-shared `API_AUTH_TOKEN` (compared via `hmac.compare_digest`) or a signed session token issued by `POST /api/v1/auth/login`.
2. **HTTP-Only Signed Session Cookie:** Cookie `cp_session=<signed_payload>` set by `POST /api/v1/auth/login` with flags:
   - `HttpOnly=True`
   - `SameSite="lax"`
   - `Path="/"`
   - `Secure=True` when `ENVIRONMENT == "production"` (or HTTPS request), `False` on local HTTP `localhost`.
   - Signed with `AUTH_SECRET_KEY` (HMAC-SHA256) and bounded by `SESSION_TTL_HOURS` (default `24`).

### 2.2 Route Authorization Matrix
| Route Prefix / Group | Read (`GET`) | Write (`POST`/`PUT`/`PATCH`/`DELETE`) | Notes |
| :--- | :--- | :--- | :--- |
| `/api/v1/health`, `/api/v1/health/ready` | Public | N/A | Readiness returns `200` or `503` |
| `/api/v1/auth/login`, `/api/v1/auth/logout`, `/api/v1/auth/session` | Public (`session`) | Public (`login`/`logout`) | `GET /auth/session` returns `{authenticated: false}` when unauthenticated |
| `/api/v1/candidate/*` | **Protected (`401`)** | **Protected (`401`)** | Personal PII & verified qualifications |
| `/api/v1/resumes/*` | **Protected (`401`)** | **Protected (`401`)** | Private uploaded resumes & generated documents |
| `/api/v1/applications/*` | **Protected (`401`)** | **Protected (`401`)** | Approval gate, answers, contacts, confirmation |
| `/api/v1/settings` | **Protected (`401`)** | **Protected (`401`)** | Masks sensitive flags; mutates system behavior |
| `/api/v1/audit/*` | **Protected (`401`)** | N/A | Audit logs, errors, AI quota runs |
| `/api/v1/companies/*`, `/sources/*`, `/discovery/*`, `/jobs/*`, `/calendar/*`, `/eligibility/*`, `/matching/*`, `/analytics/*`, `/notifications/*` | Protected when `AUTH_ENFORCE_ALL_READS=true` *(default `false` in local dev, `true` in hosted mode)* | **Protected (`401`)** | All mutating/operational routes always require auth |

- **Missing / Invalid / Expired Credentials:** Returns `401 Unauthorized` with RFC 7807 `ProblemDetail` (`type: ".../unauthorized"`) and `WWW-Authenticate: Bearer`.
- **Protected Document Download Contract (`GET /api/v1/resumes/documents/{id}/download` & `GET /api/v1/resumes/{id}/download`):**
  - Strictly enforces `require_auth` (`401` if unauthenticated).
  - Resolves server-generated storage path strictly inside configured `STORAGE_ROOT` (`Path.resolve()` containment check against traversal; uploaded filenames are never used for filesystem resolution).
  - Returns `404 Not Found` if `deleted_at IS NOT NULL` or `file_purged_at IS NOT NULL`.
  - Returns `Content-Disposition: attachment; filename="<sanitized_filename>"`, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`.

---

## 3. Phase 0 Exact Endpoint DTOs (`/health` & `/auth`)

### 3.1 Health Module (`/api/v1/health`)
- **`GET /api/v1/health`** -> `200 OK`
  ```json
  {
    "status": "ok",
    "service": "careerpilot-api",
    "version": "0.1.0",
    "environment": "development",
    "timestamp": "2026-11-27T17:15:00Z"
  }
  ```
- **`GET /api/v1/health/ready`** -> `200 OK` (all critical checks ok) or `503 Service Unavailable` (DB unreachable)
  ```json
  {
    "status": "ready",
    "checks": {
      "database": {
        "status": "ok",
        "latency_ms": 4.2,
        "detail": null
      },
      "scheduler": {
        "status": "ok",
        "mode": "APSCHEDULER"
      },
      "ai_provider": {
        "status": "unavailable",
        "provider": "DETERMINISTIC_WITH_OLLAMA"
      }
    },
    "timestamp": "2026-11-27T17:15:00Z"
  }
  ```
  - **Contract Rule:** When `SELECT 1` against PostgreSQL 18 fails or times out, HTTP status MUST be `503`, `status` is `"degraded"`, `checks.database.status` is `"error"`, and `checks.database.detail` is sanitized (no connection string or password).

### 3.2 Auth Module (`/api/v1/auth`)
- **`POST /api/v1/auth/login`**
  - Request (`AuthLoginRequest`):
    ```json
    {
      "passphrase": "string (min_length=1)",
      "issue_cookie": true
    }
    ```
    *(Accepts either `passphrase` or `token` matching configured `AUTH_PASSPHRASE` / `API_AUTH_TOKEN`)*
  - Response `200 OK` (`AuthLoginResponse`):
    ```json
    {
      "authenticated": true,
      "actor": "candidate",
      "access_token": "cp_...",
      "token_type": "bearer",
      "expires_at": "2026-11-28T17:15:00Z"
    }
    ```
  - Error `401 Unauthorized` on invalid credentials (`audit_logs` records `auth.login_failed`).
- **`POST /api/v1/auth/logout`** -> `200 OK` (`{ "authenticated": false }`, clears `cp_session` cookie).
- **`GET /api/v1/auth/session`** -> `200 OK` (`AuthSessionResponse`):
  ```json
  {
    "authenticated": true,
    "actor": "candidate",
    "auth_mode": "cookie",
    "expires_at": "2026-11-28T17:15:00Z"
  }
  ```

---

## 4. Complete Module Endpoint Contracts (`/api/v1`)

### 4.1 Candidate Module (`/api/v1/candidate`) *(All Protected)*

> **Provenance, RBAC & Verification Contract (`ADR-007` / `ADR-008`):**
> - **RBAC & Ownership:** All endpoints require `require_auth` (`401` on missing/invalid credentials) with `actor == "candidate"` (`403` otherwise), and scope every read/write strictly to the active candidate profile's `candidate_id` (`404` on unowned IDs).
> - Every DTO in `/api/v1/candidate/*` returns `origin` (`SYSTEM_SEEDED` | `USER_ENTERED` | `RESUME_EXTRACTED` | `AI_SUGGESTED`), `is_verified: bool`, and `verified_at: datetime | null` (and `source_resume_id: uuid | null` on qualification sections).
> - Initial seeded Medicaps values start `origin="SYSTEM_SEEDED", is_verified=false` and remain editable. Unknown fields (`email`, `current_city`, `current_state`, `start_date`, `graduation_date`, `cgpa`, `percentage`, `active_backlogs`) stay `null` until entered.
> - Request schemas reject/forbid auto-setting `is_verified=true` or overriding `origin` on create/update; manual edits to verified records reset `is_verified=false, verified_at=null` (promoting `SYSTEM_SEEDED` -> `USER_ENTERED` on field edit while preserving `source_resume_id`), and every mutation + verification transition logs before/after snapshots to `audit_logs`.

| Method & Path | Purpose | Request DTO / Query | Response DTO (`200`/`201`) |
| :--- | :--- | :--- | :--- |
| `GET /profile` | Get master profile + section verification counts (idempotently seeds non-fabricated `SYSTEM_SEEDED` baseline if absent) | — | `CandidateProfileResponse` (incl. `github_url`, `portfolio_url`, `linkedin_url`, `origin`, `is_verified`, `verified_at`, `preferences`, `section_counts` incl. `achievements`, `completeness_score`) |
| `PUT /profile` | Create or update master profile (resets `is_verified=false` on changes) | `CandidateProfileUpsertRequest` | `CandidateProfileResponse` |
| `POST /profile/verify`, `POST /profile/unverify` | Explicitly verify or unverify candidate core profile fields | `{ "is_verified": true }` *(optional on `/verify`)* | `VerificationStatusResponse` (`id`, `origin`, `is_verified`, `verified_at`) |
| `GET /preferences` / `PUT /preferences` | Read or update 1:1 preferences (resets `is_verified=false` on changes) | `CandidatePreferencesUpsertRequest` | `CandidatePreferencesResponse` |
| `POST /preferences/verify`, `POST /preferences/unverify` | Explicitly verify or unverify candidate preferences | `{ "is_verified": true }` *(optional on `/verify`)* | `VerificationStatusResponse` (`id`, `origin`, `is_verified`, `verified_at`) |
| `GET /availability`, `POST /availability`, `PATCH /availability/{id}`, `DELETE /availability/{id}` | Manage Jan–Apr 2027 & exam blackouts | `CandidateAvailabilityRequest` | `CandidateAvailabilityResponse` / `204` |
| `GET /skills`, `POST /skills`, `PATCH /skills/{id}`, `DELETE /skills/{id}` | CRUD skills (`origin`, `source_resume_id`, `is_verified`) | `CandidateSkillRequest` | `CandidateSkillResponse` / `204` |
| `GET /projects`, `POST /projects`, `PATCH /projects/{id}`, `DELETE /projects/{id}` | CRUD projects (`origin`, `source_resume_id`, `is_verified`) | `CandidateProjectRequest` | `CandidateProjectResponse` / `204` |
| `GET /education`, `POST /education`, `PATCH /education/{id}`, `DELETE /education/{id}` | CRUD education (`degree`, `institution`, `batch_label`, `expected_graduation_month`, `expected_graduation_year`, `cgpa`, `active_backlogs`, `origin`, `is_verified`) | `CandidateEducationRequest` | `CandidateEducationResponse` / `204` |
| `GET /experience`, `POST /experience`, `PATCH /experience/{id}`, `DELETE /experience/{id}` | CRUD experience (`origin`, `source_resume_id`, `is_verified`) | `CandidateExperienceRequest` | `CandidateExperienceResponse` / `204` |
| `GET /certifications`, `POST /certifications`, `PATCH /certifications/{id}`, `DELETE /certifications/{id}` | CRUD certifications (`origin`, `source_resume_id`, `is_verified`) | `CandidateCertificationRequest` | `CandidateCertificationResponse` / `204` |
| `GET /achievements`, `POST /achievements`, `PATCH /achievements/{achievement_id}`, `DELETE /achievements/{achievement_id}` | CRUD normalized `candidate_achievements` rows (`ADR-007`) | `CandidateAchievementRequest` | `CandidateAchievementResponse` / `204` |
| `POST /{section}/{item_id}/verify`, `POST /{section}/{item_id}/unverify` | Explicitly verify or unverify extracted/seeded/edited item (`section` in `availability\|skills\|projects\|education\|experience\|certifications\|achievements`) | `{ "is_verified": true }` *(optional; `false` unverifies)* | `VerificationStatusResponse` (`id`, `origin`, `is_verified`, `verified_at`) |
| `POST /profile/import-resume/{resume_id}` | *(Deferred to `P1-05`)* Stage extracted resume items (`origin="RESUME_EXTRACTED"\|"AI_SUGGESTED"`, `is_verified=false`, `verified_at=null`, **never overwrites `is_verified=true` records**) | `{ "sections": ["skills", "projects", "education", "experience", "certifications", "achievements"], "overwrite_unverified": true }` | `{ "imported_counts": {...}, "skipped_verified_counts": {...}, "requires_verification": true }` |

### 4.2 Companies Module (`/api/v1/companies`)
| Method & Path | Purpose | Request / Query | Response |
| :--- | :--- | :--- | :--- |
| `GET /companies` | List companies | `q`, `industry`, `is_target_priority`, `has_active_jobs`, `page`, `page_size`, `sort_by`, `sort_order` | `PaginatedResponse<CompanySummaryResponse>` |
| `POST /companies` | Create company | `CompanyCreateRequest` (`name`, `domain`, `industry`, `careers_url`, `headquarters_city`, `is_target_priority`) | `201` `CompanyDetailResponse` |
| `GET /companies/{id}` | Company detail + active sources + open job count | — | `CompanyDetailResponse` |
| `PATCH /companies/{id}` | Update company metadata | `CompanyUpdateRequest` | `CompanyDetailResponse` |
| `DELETE /companies/{id}` | Soft-delete company (`deleted_at`) | — | `204` (returns `409` if active applications exist) |
| `POST /companies/import` | Idempotent YAML/CSV/JSON seed import (100–150+ companies + bindings) | `multipart/form-data` or `CompanyImportPayload` | `{ "created": int, "updated": int, "skipped": int, "errors": [] }` |

### 4.3 Sources Module (`/api/v1/sources`)
| Method & Path | Purpose | Request / Query | Response |
| :--- | :--- | :--- | :--- |
| `GET /sources/providers` | List global `job_sources` provider catalog | — | `list[JobSourceProviderResponse]` |
| `GET /sources` | List `company_sources` bindings with `source_health` | `company_id`, `provider_key`, `is_enabled`, `circuit_state`, `page`, `page_size` | `PaginatedResponse<CompanySourceResponse>` |
| `POST /sources` | Bind a company to a `job_sources` provider | `CompanySourceCreateRequest` (`company_id`, `job_source_id`, `board_id`, `careers_url`, `feed_url`, `frequency_minutes`) | `201` `CompanySourceResponse` |
| `PATCH /sources/{id}` | Toggle `is_enabled`, adjust `frequency_minutes`, update config | `CompanySourceUpdateRequest` | `CompanySourceResponse` |
| `GET /sources/health` | Aggregate source health & circuit breaker summary | `circuit_state` | `{ "summary": {"closed": int, "open": int, "half_open": int}, "sources": [...] }` |
| `POST /sources/{id}/check` | Run immediate adapter health check & update `source_health` | — | `SourceHealthCheckResponse` |

### 4.4 Discovery Module (`/api/v1/discovery`)
| Method & Path | Purpose | Request / Query | Response |
| :--- | :--- | :--- | :--- |
| `POST /discovery/run` | Trigger discovery cycle (`409 Conflict` if `automation_runs` `RUNNING` lock active) | `{ "company_source_ids": ["uuid"] | null, "force": false }` | `202` `AutomationRunResponse` |
| `GET /discovery/status` | Current lock status, scheduler mode, last run summary | — | `{ "is_running": bool, "active_run": AutomationRunResponse | null, "scheduler_mode": str, "last_completed_run": AutomationRunResponse | null }` |
| `GET /discovery/runs` | List `automation_runs` (`run_type='DISCOVERY'`) | `status`, `page`, `page_size` | `PaginatedResponse<AutomationRunResponse>` |
| `GET /discovery/runs/{id}` | Discovery run detail + child `source_runs[]` | — | `DiscoveryRunDetailResponse` |
| `POST /discovery/ingest-url` | Manually ingest user-provided permitted job URL | `{ "url": "https://...", "company_id": "uuid | null", "notes": "str | null" }` | `201` `JobDetailResponse` (or `200` if dedup matched existing job) |
| `POST /discovery/ingest-alert` | Ingest user-authorized email/portal alert payload | `{ "provider_key": "alert_ingest", "source_label": "linkedin_alert", "raw_text": "str", "listing_url": "https://..." }` | `201` `{ "ingested_jobs": [JobSummaryResponse], "deduplicated_count": int }` |

### 4.5 Jobs Module (`/api/v1/jobs`)
- **`GET /api/v1/jobs`** — Primary search, filter, sort, and paginated listing endpoint.
  - **Supported Query Filters:**
    - `q: str | None` (title, company name, skill, description search)
    - `employment_type: list[Literal["INTERNSHIP","FRESHER","FULL_TIME","CONTRACT","OTHER"]] | None`
    - `workplace_type: list[Literal["REMOTE","HYBRID","ONSITE","UNSPECIFIED"]] | None`
    - `city: list[str] | None` (normalized Indian cities / `'Remote India'`)
    - `category: list[str] | None` (e.g., `'Backend Developer'`, `'AI/ML Engineer'`)
    - `eligibility_status: list[Literal["ELIGIBLE","REVIEW_REQUIRED","INELIGIBLE"]] | None`
    - `ppo_status: list[Literal["CONFIRMED","POSSIBLE","UNKNOWN"]] | None`
    - `ppo_tier: list[Literal["GUARANTEED_PPO","PERFORMANCE_BASED_PPO","POSSIBLE_CONVERSION","NONE"]] | None`
    - `match_category: list[Literal["EXCELLENT","GOOD","POTENTIAL","LOW"]] | None`
    - `min_score: float | None` (`0..100`)
    - `current_status: Literal["ACTIVE","EXPIRED","CLOSED"] = "ACTIVE"`
    - `is_saved: bool | None`, `is_shortlisted: bool | None`
    - `company_id: UUID | None`, `provider_key: str | None`
    - `start_from: date | None`, `start_to: date | None` *(supports Jan–Apr 2027 filtering)*
    - `published_after: datetime | None`
    - `sort_by: Literal["total_score","published_at","deadline_at","first_discovered_at","ppo_confidence"] = "total_score"`
    - `sort_order: Literal["asc","desc"] = "desc"`
    - `page`, `page_size`
  - **Response:** `PaginatedResponse<JobListItemResponse>` where each item embeds:
    - `id`, `title`, `employment_type`, `current_status`, `dedup_status`, `first_discovered_at`, `last_verified_at`
    - `company`: `{ "id", "name", "domain", "industry" }`
    - `locations`: `[{ "city", "state", "country", "workplace_type" }]`
    - `dates`: `{ "published_at", "deadline_at", "expected_start_date", "internship_duration_months" }`
    - `compensation`: `{ "stipend_min", "stipend_max", "salary_min", "salary_max", "currency", "period" }`
    - `ppo_status`: `{ "status", "tier", "confidence", "evidence_type", "evidence_url" }`
    - `match_summary`: `{ "eligibility_status", "total_score", "match_category", "is_saved", "is_shortlisted", "scored_at" } | null`
    - `original_url`: `str | null`, `application_url`: `str | null`

- **Additional Jobs Endpoints:**
  - `GET /api/v1/jobs/{id}` -> `JobDetailResponse` (adds `description_html_sanitized`, `required_skills[]`, `preferred_skills[]`, `benefits[]`, `links[]`, `eligibility_requirements`, full `match_detail`, and `ppo_evidence` with `ppo_excerpt` + `ppo_verified_at`).
  - `GET /api/v1/jobs/{id}/history` -> `list[JobHistoryEventResponse]` (chronological `job_history` audit trail).
  - `POST /api/v1/jobs/compare` -> Request `{ "job_ids": ["uuid"] }` (`min_length=2, max_length=4`); returns `{ "jobs": [JobDetailResponse], "comparison_matrix": {...} }`.
  - `PATCH /api/v1/jobs/{id}/save` -> Request `{ "is_saved": bool }`; returns `{ "job_id": "uuid", "is_saved": bool, "saved_at": "datetime | null" }`.
  - `PATCH /api/v1/jobs/{id}/shortlist` -> Request `{ "is_shortlisted": bool }`; returns `{ "job_id": "uuid", "is_shortlisted": bool, "shortlisted_at": "datetime | null" }`.

### 4.6 Opportunity Calendar Module (`/api/v1/calendar`)
- **`GET /api/v1/calendar/opportunities`**
  - Query: `from_date: date = 2027-01-01`, `to_date: date = 2027-04-30`, `include_deadlines: bool = true`, `include_blackouts: bool = true`, `include_follow_ups: bool = true`
  - Response `200 OK` (`CalendarOpportunitiesResponse`):
    ```json
    {
      "window": { "from_date": "2027-01-01", "to_date": "2027-04-30" },
      "events": [
        {
          "id": "uuid",
          "event_type": "EXPECTED_START | APPLICATION_DEADLINE | EXAM_BLACKOUT | FOLLOW_UP | INTERVIEW",
          "date": "2027-01-15",
          "end_date": null,
          "title": "Acme Tech — Backend Intern (Confirmed PPO)",
          "entity_type": "job | availability | follow_up | application",
          "entity_id": "uuid",
          "metadata": { "ppo_status": "CONFIRMED", "match_score": 88.5 }
        }
      ],
      "conflicts": [
        {
          "date_range": ["2027-04-10", "2027-04-20"],
          "exam_label": "8th Semester Exams",
          "affected_job_ids": ["uuid"]
        }
      ]
    }
    ```

### 4.7 Eligibility, Matching & PPO Intelligence (`/api/v1/eligibility`, `/matching`, `/jobs/{id}/ppo`)
| Method & Path | Purpose | Request / Query | Response |
| :--- | :--- | :--- | :--- |
| `POST /eligibility/evaluate` | Run deterministic eligibility checks (`ELIGIBLE`/`REVIEW_REQUIRED`/`INELIGIBLE`) | `{ "job_ids": ["uuid"] | null }` *(null = all active)* | `{ "evaluated_count": int, "eligible": int, "review_required": int, "ineligible": int }` |
| `GET /jobs/{id}/eligibility` | Retrieve deterministic eligibility breakdown for a job | — | `{ "job_id": "uuid", "eligibility_status": str, "reasons": [{"rule": str, "status": str, "reason": str, "missing_info": bool}] }` |
| `POST /matching/evaluate` | Run 7-weight scoring engine (deterministic + optional ST/Ollama/Gemini) | `{ "job_ids": ["uuid"] | null, "use_ai_explanations": false }` | `{ "scored_count": int, "excellent": int, "good": int, "potential": int, "low": int }` |
| `GET /jobs/{id}/match` | Full 7-dimension match score, missing skills, confidence, weights snapshot | — | `JobMatchDetailResponse` |
| `GET /jobs/{id}/ppo` | Read persisted PPO evidence classification | — | `JobPpoDetailResponse` (`ppo_status`, `ppo_tier`, `ppo_evidence_type`, `ppo_evidence_url`, `ppo_excerpt`, `ppo_confidence`, `ppo_verified_at`) |
| `POST /jobs/{id}/ppo/analyze` | Trigger PPO evidence classification via `matching/ppo/` + shared `sources` HTTP client | `{ "check_company_pages": true }` | `JobPpoDetailResponse` |

### 4.8 Resume Studio Module (`/api/v1/resumes`) *(All Protected)*

> **Security & Privacy Invariants (`ADR-008`):**
> - Uploads enforce a `10 MiB` (`10,485,760` bytes) bounded streaming limit (`413`), magic-byte + MIME verification (`%PDF-` / `PK\x03\x04`), DOCX ZIP-bomb limits (`<= 250` entries, `<= 25 MiB` total decompressed bytes, `<= 10 MiB` per entry, `<= 100:1` ratio), and sanitized `422` rejection for encrypted/password-protected or malformed files.
> - Storage filenames are always server-generated UUID4 keys (`resumes/<candidate_id>/<uuid4>.<ext>`); uploaded filenames are display-only and never trusted as filesystem paths; raw file bytes, `parsed_text`, `parsed_payload`, and PII are never logged.
> - Uploads always create `is_master=false`. Designating or replacing a master requires explicit `POST /resumes/{id}/set-master` confirmation (`confirm_master_designation: true`).

| Method & Path | Purpose | Request / Query | Response |
| :--- | :--- | :--- | :--- |
| `POST /resumes/upload` | Upload PDF/DOCX (`max 10 MiB`, extension + MIME + magic-byte + ZIP-bomb & encryption checked) with `is_master=false` & deterministic baseline text/section persistence (`P1-04`) | `multipart/form-data` (`file`, `version_label`) | `201` `ResumeDetailResponse` |
| `GET /resumes` | List candidate resumes (master + versions) | `include_archived: bool = false`, `page`, `page_size`, `sort_by`, `sort_order` | `PaginatedResponse<ResumeSummaryResponse>` |
| `GET /resumes/{id}` | Resume detail with `sections[]`, `skills[]`, and provenance metadata (no raw storage filesystem path exposed) | — | `ResumeDetailResponse` |
| `POST /resumes/{id}/extract` | *(Deferred to `P1-05`)* Run or re-run skill taxonomy & consent-gated AI extraction (`GEMINI` requires `GEMINI_ENABLED=true`, `external_ai_consent=true`, and `allow_external_ai=true`) | `{ "mode": "DETERMINISTIC" \| "OLLAMA" \| "GEMINI", "allow_external_ai": false }` | `ResumeDetailResponse` |
| `POST /resumes/{id}/set-master` | Atomically designate or replace active master resume (archives prior master; original files preserved) | `{ "confirm_master_designation": true }` | `ResumeSummaryResponse` |
| `POST /resumes/{id}/archive` | Archive a non-master, non-deleted resume (`409` if `is_master=true`; physical file preserved) | — | `ResumeSummaryResponse` |
| `DELETE /resumes/{id}` | Soft-delete non-master resume (`409` if `is_master=true`), purge unreferenced physical file (`file_purged_at`), retain `source_resume_id` provenance row | — | `204` |
| `POST /resumes/{id}/analyze` | ATS keyword & gap analysis against a `job_id` or `target_role` | `{ "job_id": "uuid \| null", "target_role": "str \| null" }` | `201` `ResumeAnalysisResponse` |
| `POST /resumes/generate` | Generate factual tailored `RESUME_DOCX`/`RESUME_PDF` or `COVER_LETTER_*` from verified profile only | `{ "source_resume_id": "uuid \| null", "job_id": "uuid \| null", "target_role": "str \| null", "doc_types": ["RESUME_DOCX", "RESUME_PDF"], "template_key": "calm_ats_v1" }` | `201` `{ "documents": [GeneratedDocumentResponse] }` |
| `GET /resumes/documents` | List generated documents (`factual_verification_passed` included) | `job_id`, `doc_type`, `page`, `page_size` | `PaginatedResponse<GeneratedDocumentResponse>` |
| `GET /resumes/documents/{id}/download` | Authenticated binary download of generated DOCX/PDF | — | `200` Binary stream (`Content-Disposition: attachment`, `nosniff`) |
| `GET /resumes/{id}/download` | Authenticated binary download of uploaded resume (`404` if soft-deleted/purged) | — | `200` Binary stream (`Content-Disposition: attachment`, `nosniff`, `private, no-store`) |

### 4.9 Applications & Human Approval Module (`/api/v1/applications`) *(All Protected)*
| Method & Path | Purpose | Request / Query | Response |
| :--- | :--- | :--- | :--- |
| `POST /applications` | Create application draft (`409 Conflict` on duplicate `(candidate_id, job_id)`) | `{ "job_id": "uuid", "application_method": "COMPANY_PORTAL" }` | `201` `ApplicationDetailResponse` |
| `GET /applications` | List applications | `state`, `tracker_stage`, `page`, `page_size`, `sort_by`, `sort_order` | `PaginatedResponse<ApplicationSummaryResponse>` |
| `GET /applications/{id}` | Full application detail (job, strategy, answers, checklist, documents, current approval) | — | `ApplicationDetailResponse` |
| `GET /applications/{id}/strategy` | Compute/read Application Strategy recommendation (official portal, referral availability, method, docs) | — | `ApplicationStrategyResponse` |
| `GET /applications/{id}/answers` / `PUT /applications/{id}/answers` | Read or upsert application form Q&A fields (`is_verified` enforced before approval) | `list[ApplicationAnswerUpsert]` | `list[ApplicationAnswerResponse]` |
| `GET /applications/{id}/checklist` / `PATCH /applications/{id}/checklist` | Read or toggle readiness checklist items | `{ "item_key": str, "is_completed": bool, "notes": str | null }` | `list[ApplicationChecklistItemResponse]` |
| `POST /applications/{id}/prepare` | Trigger Playwright/strategy form preparation (`DRAFT\|NEEDS_REVISION` -> `PREPARING` -> `READY_FOR_REVIEW`). **NEVER submits.** | `{ "run_playwright_prefill": false, "selected_resume_id": "uuid | null", "selected_generated_doc_id": "uuid | null", "selected_cover_letter_doc_id": "uuid | null" }` | `ApplicationDetailResponse` |
| `POST /applications/{id}/request-approval` | Freeze canonical review payload, compute `snapshot_hash`, move `READY_FOR_REVIEW` -> `AWAITING_APPROVAL` | `{ "notes": "str | null" }` | `{ "application_id": "uuid", "state": "AWAITING_APPROVAL", "snapshot_hash": "sha256...", "review_snapshot": {...} }` |
| `POST /applications/{id}/approve` | **Explicit Human Approval Gate.** Requires matching `snapshot_hash`! Inserts immutable `user_approvals` row, sets `current_approval_id`, transitions `AWAITING_APPROVAL` -> `APPROVED`. | `{ "snapshot_hash": "sha256...", "confirm_human_review": true, "notes": "str | null" }` | `ApplicationApprovalResponse` (`409` if `snapshot_hash` stale or wrong state) |
| `POST /applications/{id}/request-revision` | Reject current draft & return to `NEEDS_REVISION` (logs `user_approvals` `REVISION_REQUESTED`) | `{ "notes": "str (min_length=1)" }` | `ApplicationDetailResponse` |
| `POST /applications/{id}/withdraw` | Withdraw application (`state = 'WITHDRAWN'`, `tracker_stage = 'WITHDRAWN'`) | `{ "reason": "str | null" }` | `ApplicationDetailResponse` |
| `PATCH /applications/{id}/confirmation` | Record manual submission & confirmation reference (`APPROVED` -> `SUBMITTED` -> `CONFIRMATION_RECORDED`) | `{ "submitted_at": "datetime", "confirmation_reference": "str | null", "confirmation_notes": "str | null", "mark_confirmed": true }` | `ApplicationDetailResponse` (`409` if `current_approval_id` is NULL or state != `APPROVED`/`SUBMITTED`) |
| `PATCH /applications/{id}/stage` | Update post-submission `tracker_stage` (`ASSESSMENT_RECEIVED`, `INTERVIEW_SCHEDULED`, `REJECTED`, `SELECTED`, etc.) | `{ "tracker_stage": str, "notes": str | null }` | `ApplicationDetailResponse` |
| `GET /applications/{id}/timeline` | Chronological `application_events` + `user_approvals` timeline | — | `list[ApplicationTimelineEventResponse]` |
| `GET /applications/{id}/contacts`, `POST /applications/{id}/contacts`, `PATCH /contacts/{contact_id}`, `DELETE /contacts/{contact_id}` | CRUD public/user-entered `recruiter_contacts` | `RecruiterContactRequest` | `RecruiterContactResponse` / `204` |
| `GET /applications/{id}/follow-ups`, `POST /applications/{id}/follow-ups`, `PATCH /follow-ups/{follow_up_id}`, `GET /follow-ups/upcoming` | CRUD `follow_ups` & upcoming reminders | `FollowUpRequest` | `FollowUpResponse` / `PaginatedResponse<FollowUpResponse>` |

### 4.10 Analytics Module (`/api/v1/analytics`)
All metrics derive strictly from live PostgreSQL queries (zero hardcoded demo numbers).

| Endpoint | Response Fields |
| :--- | :--- |
| `GET /analytics/overview` | `total_jobs_discovered`, `jobs_discovered_today`, `eligible_jobs`, `excellent_matches`, `confirmed_ppo_opportunities`, `possible_ppo_opportunities`, `applications_awaiting_approval`, `applications_submitted`, `interviews_received`, `response_rate_pct` |
| `GET /analytics/sources` | Per-provider & per-source metrics: `total_jobs`, `active_jobs`, `last_run_status`, `success_rate_pct`, `avg_retrieved_count`, `consecutive_failures` |
| `GET /analytics/locations` | `[{ "city": str, "workplace_type": str, "total_jobs": int, "eligible_jobs": int }]` |
| `GET /analytics/categories` | `{ "by_category": [...], "by_employment_type": [...] }` (internship vs fresher breakdown) |
| `GET /analytics/ppo` | `{ "confirmed": int, "possible": int, "unknown": int, "by_tier": {...} }` |
| `GET /analytics/match-distribution` | `{ "excellent_85_100": int, "good_70_84": int, "potential_55_69": int, "low_below_55": int, "unscored": int }` |
| `GET /analytics/funnel` | Counts per `tracker_stage` + `interview_conversion_rate_pct` + `company_response_rate_pct` |
| `GET /analytics/resumes` | Per-resume/document version counts: `applications_count`, `interviews_count`, `response_rate_pct` |
| `GET /analytics/skills` | Top demanded skills across active jobs vs candidate verified coverage (`matched` vs `gap`) |

### 4.11 Notifications, Settings & Audit Modules (`/notifications`, `/settings`, `/audit`)
- **`/api/v1/notifications`**
  - `GET /notifications` (`is_read`, `category`, `page`, `page_size`) -> `PaginatedResponse<NotificationResponse>` + `unread_count` header/summary endpoint (`GET /notifications/unread-count`).
  - `PATCH /notifications/{id}/read` -> `{ "is_read": true, "read_at": "datetime" }` *(Auth required)*.
  - `POST /notifications/mark-all-read` -> `{ "updated_count": int }` *(Auth required)*.
- **`/api/v1/settings`** *(All Protected)*
  - `GET /settings` -> `SystemSettingsBundleResponse` (`scoring_weights`, `target_locations`, `target_categories`, `scheduler_config`, `ai_provider_config`, `notification_preferences`, `ppo_preferences`).
  - `PUT /settings` -> Validates `scoring_weights` sum to `1.00` (±`0.001`), persists atomically, logs before/after to `audit_logs`.
- **`/api/v1/audit`** *(All Protected)*
  - `GET /audit/logs` (`actor`, `action`, `entity_type`, `page`, `page_size`) -> `PaginatedResponse<AuditLogResponse>`
  - `GET /audit/errors` (`module`, `severity`, `is_resolved`, `page`, `page_size`) -> `PaginatedResponse<AutomationErrorResponse>`
  - `GET /audit/ai-runs` (`provider`, `task_type`, `status`, `page`, `page_size`) -> `PaginatedResponse<AiAnalysisRunResponse>`
  - `GET /audit/automation-runs` (`run_type`, `status`, `page`, `page_size`) -> `PaginatedResponse<AutomationRunResponse>`

---

## 5. Application Approval State Machine Matrix (Mandatory Safety Gate)

> **Non-Negotiable Safety Rule (`MASTER_SPEC.md` §19 & §29.10):**  
> **NO APPLICATION MAY BE SUBMITTED AUTOMATICALLY.**  
> Playwright form preparation (`PREPARING` -> `READY_FOR_REVIEW`) may only open supported pages, map verified fields, attach approved factual documents, and capture review screenshots/validation checks. Any CAPTCHA, login wall, or submit button immediately halts automation and hands off to the human candidate.

### 5.1 State Transition Table

| From State | Trigger / Endpoint | To State | Preconditions & DB Invariants | Allowed Actor | Side Effects |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *(None)* | `POST /applications` | `DRAFT` | No existing `(candidate_id, job_id)` row (`UNIQUE` guard); job `current_status = 'ACTIVE'` | Authenticated Human | Creates `applications` + default `application_checklists`; logs `application_events` |
| `DRAFT` / `NEEDS_REVISION` | `POST /applications/{id}/prepare` | `PREPARING` -> `READY_FOR_REVIEW` *(or `FAILED`)* | Selected docs exist & have `factual_verification_passed = TRUE`; invalidates any prior `snapshot_hash` | Authenticated Human (triggers backend/Playwright preparer) | Populates fields/answers; captures validation report; logs `PREPARED` event |
| `READY_FOR_REVIEW` | `POST /applications/{id}/request-approval` | `AWAITING_APPROVAL` | All required `application_checklists` completed; required `application_answers` verified; computes SHA-256 `snapshot_hash` | Authenticated Human | Freezes canonical `snapshot_payload` & `snapshot_hash`; creates `APPROVAL_REMINDER` notification |
| `AWAITING_APPROVAL` | `POST /applications/{id}/approve` | `APPROVED` | **Human-only endpoint.** Request `snapshot_hash == applications.snapshot_hash`; `confirm_human_review == true`; inserts immutable `user_approvals` (`APPROVED`); sets `current_approval_id` (enforced by DB `CHECK`) | **Authenticated Human ONLY** *(Playwright/AI/scheduler strictly forbidden)* | Sets `applications.current_approval_id`; logs `APPROVED` in `application_events` & `audit_logs` |
| `AWAITING_APPROVAL` / `READY_FOR_REVIEW` | `POST /applications/{id}/request-revision` | `NEEDS_REVISION` | Non-empty `notes`; clears `snapshot_hash` and `current_approval_id = NULL` | Authenticated Human | Inserts immutable `user_approvals` (`REVISION_REQUESTED`); logs `REVISION_REQUESTED` event |
| `APPROVED` | `PATCH /applications/{id}/confirmation` (`mark_confirmed=false`) | `SUBMITTED` | `current_approval_id IS NOT NULL` (DB `CHECK` enforced); `submitted_at` provided | **Authenticated Human ONLY** | Sets `submitted_at`, updates `tracker_stage = 'APPLIED'`; logs `SUBMITTED` event |
| `APPROVED` / `SUBMITTED` | `PATCH /applications/{id}/confirmation` (`mark_confirmed=true`) | `CONFIRMATION_RECORDED` | `current_approval_id IS NOT NULL` & `submitted_at IS NOT NULL` (DB `CHECK` enforced) | **Authenticated Human ONLY** | Persists `confirmation_reference`, `confirmation_recorded_at`, `tracker_stage = 'APPLIED'`; logs `CONFIRMATION_RECORDED` |
| `PREPARING` | Internal worker error / CAPTCHA / wall | `FAILED` *(or `READY_FOR_REVIEW` w/ manual handoff note)* | Captures sanitized `automation_errors` | System Worker (never auto-submits) | Records error context; never transitions to `APPROVED` or `SUBMITTED` |
| `DRAFT`..`AWAITING_APPROVAL` | Job expiration sync (`jobs.current_status` -> `EXPIRED`/`CLOSED`) | `EXPIRED` | Only pre-submission states expire automatically | Scheduler / System | Logs `STATE_CHANGED` event & `DEADLINE_REMINDER`/alert |
| Any state except `CONFIRMATION_RECORDED` | `POST /applications/{id}/withdraw` | `WITHDRAWN` | Terminal state | Authenticated Human | Sets `state = 'WITHDRAWN'`, `tracker_stage = 'WITHDRAWN'`; logs event |

### 5.2 Forbidden Transitions (Explicitly Blocked at Service + DB Level)
1. **Direct skip to `APPROVED`, `SUBMITTED`, or `CONFIRMATION_RECORDED` without a `user_approvals` row:** Blocked by PostgreSQL `ck_applications_approval_gate` (`CHECK (state NOT IN ('APPROVED', 'SUBMITTED', 'CONFIRMATION_RECORDED') OR current_approval_id IS NOT NULL)`).
2. **Automated browser submission:** `PlaywrightFormPreparer` has **zero** `submit()`/`click(submit)` execution capability and zero access to `/approve` or `/confirmation`.
3. **Approval reuse after edits:** Any mutation to `application_answers`, `application_documents`, or `selected_*_doc_id` while `APPROVED` or `AWAITING_APPROVAL` resets `state` to `NEEDS_REVISION`, clears `current_approval_id`, and forces fresh human review and a new `snapshot_hash`.
4. **Implicit submission:** Opening a portal page or completing prefill NEVER marks an application `SUBMITTED` (`MASTER_SPEC.md` §22).
