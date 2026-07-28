# CLAUDE.md — VerifyNG Project Context

## What This Project Is
VerifyNG is a B2B SaaS API that verifies Nigerian identity documents (NIN, Passport, Driver's Licence).
It extracts fields from ID document images using AI, detects forged documents, validates extracted data,
and returns structured JSON — for use in KYC/KYB compliance workflows.

Full PRD is in: `PRD.md` — read it before making architectural decisions.

## Tech Stack
- **API:** FastAPI (Python 3.11) with Uvicorn
- **ML Models:** HuggingFace Transformers (Donut for extraction, ResNet-50 for fraud)
- **Image Processing:** OpenCV + Pillow
- **Database:** PostgreSQL via Supabase
- **File Storage:** Supabase Storage (encrypted, private)
- **Cache / Rate Limit:** Redis via Upstash
- **Dashboard:** Next.js 14 + Tailwind CSS
- **API Hosting:** Railway
- **Dashboard Hosting:** Vercel
- **Error Monitoring:** Sentry

## Repository Structure
Follow the structure defined in PRD.md Section 8.2 exactly.
Do NOT reorganise folder structure without asking.

## Critical Rules — Read Before Every Task

1. **Never commit secrets.** API keys, database URLs, and model paths go in `.env` only.
   `.env` is in `.gitignore`. Use `.env.example` with placeholder values for the repo.

2. **Never log document images or raw identity data.** Log only: verification_id, status, 
   processing_time_ms, error_code. Never log NIN numbers, names, or base64 images.

3. **Audit records are immutable.** The `audit_records` table is append-only.
   Never write UPDATE or DELETE statements against it.

4. **Models load at startup, not per-request.** All ML models are loaded once in the
   FastAPI lifespan context and stored in `app.state`. Never reload per request.

5. **Every endpoint requires API key auth.** No public endpoints except `/health`.

6. **Images are temporary.** Delete temp files from `/tmp/` after every request completes,
   whether or not the request succeeded.

7. **NDPA compliance:** Never store raw images longer than the customer's retention setting
   (default 90 days). Always encrypt at rest.

8. **Error responses must use the error codes defined in PRD.md Section 10.3.**
   Do not invent new error codes without updating PRD.md.

## Running the Project Locally

```bash
# Start dependencies
docker-compose up -d

# Install Python deps
pip install -r requirements.txt

# Start API
uvicorn api.main:app --reload --port 8000

# API docs at: http://localhost:8000/docs
# Health check: http://localhost:8000/health
```

## Running Tests
```bash
pytest tests/ -v
```

## Environment Variables
All required environment variables are in `.env.example`.
Never hardcode values — always use `settings.VARIABLE_NAME` from `api/config.py`.

## Database Migrations
Migrations live in `supabase/migrations/`.
Run locally with: `supabase db reset`
Apply to production: `supabase db push`

## Model Weights
Model weights are NOT in the repository.
They are stored in Supabase Storage bucket `model-weights`.
The startup script downloads them automatically if not present locally.
Local path: `api/ml/weights/` (gitignored)

## When Building a New Feature
1. Check PRD.md to see if it's in scope
2. Write tests in `tests/` first (TDD preferred)
3. Implement in the appropriate service file under `api/services/`
4. Add the endpoint to the appropriate router under `api/routers/`
5. Update `.env.example` if you add a new environment variable
6. Do not modify the database schema directly — create a migration file

## Current Phase
**Phase 0** — Foundation only. No ML models yet. Build skeleton, DB schema, 
pre-processing pipeline, and authentication. See PRD.md Section 17.
