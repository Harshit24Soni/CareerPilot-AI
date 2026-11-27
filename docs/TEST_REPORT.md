# CAREERPILOT AI — TEST REPORT

**Owner:** `qa-engineer`  
**Rule:** Record verbatim execution results only (commit SHA, branch, exact command, pass/fail/skip counts, coverage %, and raw summary output). No fabricated or extrapolated metrics.

## Recorded Test Runs

### 1. `P0-01` — `.gitignore` Secret & Artifact Exclusion Verification
- **Branch:** `main` (pre-commit check before `P0-01` commit)
- **Command:** `git check-ignore -v .env .env.local .venv/ backend/__pycache__/ frontend/node_modules/ frontend/playwright-report/ uploads/resume.pdf backend/storage/doc.docx backup.sql secret.pem; git check-ignore -v .env.example infra/postgres/init.sql`
- **Result:** Passed (exit code `0`)
- **Output Summary:**
  - Ignored: `.env`, `.env.local`, `.venv/`, `backend/__pycache__/`, `frontend/node_modules/`, `frontend/playwright-report/`, `uploads/resume.pdf`, `backend/storage/doc.docx`, `backup.sql`, `secret.pem`
  - Explicitly NOT ignored (negated): `.env.example`, `infra/postgres/init.sql`
