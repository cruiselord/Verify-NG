# VerifyNG

**Nigerian Identity OCR & KYC/KYB Verification Platform**

VerifyNG is a B2B SaaS API that verifies Nigerian identity documents — NIN slips, International Passports, Driver's Licences, Voter's Cards, and more. It extracts fields from ID document images using AI (OvisOCR2 via LM Studio), detects forged documents, validates extracted data, and returns structured JSON for KYC/KYB compliance workflows.

**Live API:** `https://verify-api-production-243f.up.railway.app`  
**Dashboard:** `https://dashboard-alpha-liart-56.vercel.app`  
**API Docs (Swagger):** `https://verify-api-production-243f.up.railway.app/docs`

---

## Table of Contents

- [Architecture](#architecture)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [How It Works](#how-it-works)
- [API Endpoints](#api-endpoints)
- [Authentication](#authentication)
- [Document Types Supported](#document-types-supported)
- [Project Structure](#project-structure)
- [Local Development Setup](#local-development-setup)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [Environment Variables](#environment-variables)
- [Database Schema](#database-schema)
- [Dashboard](#dashboard)
- [Roadmap](#roadmap)
- [Recreating This Project](#recreating-this-project)
- [GitHub / Source](#github--source)

---

## Architecture

```
                    ┌──────────────────────┐
                    │   Dashboard (Vercel) │
                    │   Next.js 16 + TS    │
                    └──────┬───────────────┘
                           │ HTTPS / JWT or API Key
                           ▼
┌──────┐         ┌──────────────────────────────────┐
│Client│────────►│   FastAPI + Uvicorn (Railway)     │
└──────┘         │   api.verifing.co                 │
                 │                                   │
                 │   ┌──────────┐   ┌─────────────┐  │
                 │   │ Sandbox  │   │  Production  │  │
                 │   │ (Mock)   │   │  (Live OCR)  │  │
                 │   └──────────┘   └──────┬───────┘  │
                 │                          │          │
                 └──────────────────────────┼──────────┘
                                            │
                    ┌───────────────────────┼───────────┐
                    │                       │           │
                    ▼                       ▼           ▼
            ┌──────────────┐     ┌────────────────┐ ┌──────┐
            │   Supabase   │     │ LM Studio      │ │Redis │
            │  PostgreSQL  │     │ OvisOCR2 Model │ │Upstash│
            │  + Storage   │     │ (on laptop)    │ │      │
            └──────────────┘     └────────────────┘ └──────┘
```

### OCR Architecture

VerifyNG uses **OvisOCR2** hosted on a local laptop via **LM Studio** as the OCR engine. The laptop runs a Cloudflare tunnel (`cloudflared`) that exposes LM Studio to the internet. Railway calls this tunnel URL for OCR extraction.

This avoids GPU hosting costs during the MVP phase. In production, the model would be containerized and deployed alongside the API.

---

## Features

### Current

- **17 supported document types** — NIN, Passport, Driver's Licence, Voter's Card, BVN, CAC documents, and more
- **AI field extraction** — extracts name, DOB, ID numbers, addresses, dates from document images
- **Bilingual parser** — handles English/French passport format from OvisOCR2
- **MRZ parsing** — ICAO-standard passport MRZ line extraction
- **Fraud detection** — OpenCV-based forgery analysis (Laplacian variance, field confidence checks)
- **Field validation** — format validation, expiry checks, age verification per document type
- **Driver's Licence parser** — Nigerian DL format (surname, firstname, address)
- **Date normalization** — bilingual date conversion (`09 MAY / MAI 22` → `09/05/2022`)
- **Audit trail** — immutable append-only audit records for compliance
- **API key auth** — `vng_live_` / `vng_test_` prefixed keys with environment separation
- **JWT auth** — Supabase Auth email login for dashboard
- **Rate limiting** — Redis-backed per-customer rate limits (starter: 10/min, growth: 60/min, scale: 300/min)
- **Quota enforcement** — monthly verification caps per plan
- **Usage alerts** — email notification at 80% and 100% quota
- **Sandbox mode** — mock responses for development and testing
- **Batch verification** — up to 3 documents per batch
- **Image storage** — encrypted upload to Supabase Storage (fire-and-forget, no response-time impact)
- **Dashboard** — real-time analytics, verification history, API key management, audit search
- **Sentry monitoring** — error tracking and performance monitoring
- **LM Studio tunnel** — exposes local OCR model via Cloudflare tunnel for Railway access

### Coming Soon

- **Voter's Card (PVC) support** — full parser, validator, and mock data
- **Webhooks** — POST verification results to customer endpoints
- **Manual review UI** — compliance team can inspect flagged documents (backed by stored images)
- **KYB module** — CAC certificate + CO7/CO2 extraction for business verification
- **BVN cross-reference** — NIBSS integration for BVN validation
- **Facial matching** — selfie vs ID photo comparison
- **MRZ deep validation** — checksum verification for passport MRZ
- **Billing** — Paystack subscription integration
- **Self-serve signup** — email → sandbox key → upgrade to live

---

## Tech Stack

| Layer | Technology | Hosting |
|-------|-----------|---------|
| API Framework | FastAPI (Python 3.11) | Railway |
| OCR Engine | OvisOCR2 via LM Studio | Local laptop + Cloudflare tunnel |
| Image Processing | OpenCV + Pillow | — |
| Database | PostgreSQL | Supabase |
| File Storage | Supabase Storage (encrypted) | Supabase |
| Cache / Rate Limit | Redis | Upstash |
| Dashboard | Next.js 16 + TypeScript | Vercel |
| UI Components | Tailwind CSS v4, Framer Motion, Lucide Icons, Recharts | — |
| Auth | Supabase Auth (email) + API Keys | Supabase |
| Monitoring | Sentry | Sentry |
| CI | GitHub Actions | GitHub |

---

## How It Works

### Verification Pipeline

```
Upload Image → Preprocess → OCR Extract → Classify → Fraud Check → Validate → Audit → Response
```

1. **Preprocess** — validate file size/format, convert EXIF orientation, deskew, enhance contrast, resize for model
2. **OCR Extract** — send image to OvisOCR2 via LM Studio tunnel; parse returned JSON into structured fields
3. **Classify** — determine document type from OCR text + optional user hint
4. **Fraud Check** — analyze Laplacian variance for photoshopping, check field confidence, detect low-quality cues
5. **Validate** — verify field formats (e.g. NIN = 11 digits), expiry dates, age ≥ 18
6. **Audit** — create append-only immutable audit record
7. **Store** — save verification result to PostgreSQL; upload original image to Supabase Storage (background)
8. **Respond** — return structured JSON with extracted fields, authenticity score, fraud signals, raw OCR text

### OCR Parsing

For each document type, the parser has specialized field extraction:

- **Bilingual text** (`_parse_bilingual_text`): Handles LM Studio's `English / French\nValue` output format used for passports
- **MRZ parsing** (`_parse_mrz`): Extracts passport information from ICAO-standard MRZ lines
- **DL parsing** (`_parse_dl_name`, `_parse_dl_address`): Handles Nigerian DL format with `SURNAME, FIRSTNAME MIDDLENAME`
- **Normal parsers**: Each doc type (NIN, PVC, BVN, CAC, etc.) has its own `FIELD_PATTERNS` regex set

---

## API Endpoints

### KYC Verification

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/kyc/verify` | Verify a single document image |
| `POST` | `/kyc/batch` | Batch verify up to 3 documents |

**Request body** (`/kyc/verify`):
```json
{
  "image_base64": "<base64-encoded image>",
  "image_format": "jpeg",
  "id_type": "AUTO",
  "metadata": {
    "reference_id": "cust-123"
  }
}
```

**Response**:
```json
{
  "verification_id": "vrf_01J6X...",
  "status": "COMPLETED",
  "document_type": "NIN_SLIP",
  "is_authentic": true,
  "authentication_score": 0.94,
  "fields": {
    "nin": { "value": "12345678901", "confidence": 0.99 },
    "surname": { "value": "OLADELE", "confidence": 0.97 }
  },
  "validation": { "all_valid": true, "checks": {}, "warnings": [] },
  "fraud_check": { "status": "AUTHENTIC", "score": 0.94, "signals_detected": [] },
  "raw_content": "...",
  "audit_record_id": "aud_01J6X..."
}
```

### Sandbox

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/sandbox/verify` | Get mock response for testing |

### Verifications

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/verifications` | List verifications (paginated, filterable) |
| `GET` | `/verifications/{id}` | Get single verification detail |

### Audit

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/audit/{id}` | Get audit record |
| `GET` | `/audit/{id}/pdf` | Export audit record as text |

### Account

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/account/keys` | Create API key |
| `DELETE` | `/account/keys/{id}` | Revoke API key |
| `GET` | `/account/usage` | Get usage stats |
| `GET` | `/auth/me` | Get profile (JWT only) |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |

---

## Authentication

Two auth methods are supported:

### API Key

```
Authorization: Bearer vng_live_<64-char-hex>
Authorization: Bearer vng_test_<64-char-hex>
```

API keys are hashed with SHA-256 before storage. The raw key is only shown once on creation. Keys support two environments:

- `vng_live_` — production verifications (counts against quota)
- `vng_test_` — free testing (no quota counted)

### JWT (Dashboard)

```
Authorization: Bearer <supabase-jwt>
```

JWT tokens are obtained via Supabase Auth email login on the dashboard. The dashboard automatically uses JWT when logged in via email.

---

## Document Types Supported

| Type | Status | Fields Extracted |
|------|--------|-----------------|
| NIN Slip | ✅ Stable | NIN, surname, firstname, middle name, DOB, gender, address, issue/expiry date |
| International Passport | ✅ Stable | Surname, given names, passport number, nationality, DOB, gender, place of birth, issue/expiry date, MRZ |
| Driver's Licence | ✅ Stable | Licence number, surname, firstname, DOB, issue/expiry date, licence class, state of issue, blood group, next_of_kin |
| Voter's Card (PVC) | ⚠️ Experimental | VIN, surname, firstname, DOB, gender |
| BVN Card | ⚠️ Experimental | Account name, BVN, bank name |
| CAC Certificate | ⚠️ Experimental | Company name, RC number, issue date |
| Residence Permit | ⚠️ Experimental | — |
| ECOWAS Card | ⚠️ Experimental | — |
| Birth Certificate | ⚠️ Experimental | — |
| TIN Certificate | ⚠️ Experimental | — |
| Employee ID | ⚠️ Experimental | — |
| Student ID | ⚠️ Experimental | — |
| Utility Bill | ⚠️ Experimental | — |
| Bank Statement | ⚠️ Experimental | — |
| CAC Status Report | ⚠️ Experimental | — |
| CAC Form CO7 | ⚠️ Experimental | — |
| CAC Form 1.1 | ⚠️ Experimental | — |

---

## Project Structure

```
verifyng/
├── api/                          # FastAPI application
│   ├── main.py                   # App entry point, lifespan, router mounting
│   ├── config.py                 # Pydantic settings (env vars)
│   ├── middleware/
│   │   ├── auth.py               # API key + JWT auth (get_auth_context)
│   │   ├── jwt_auth.py           # Supabase JWT verification
│   │   └── rate_limiter.py       # Redis-backed rate limiting
│   ├── ml/
│   │   ├── llm_ocr.py            # OvisOCR2 client + all parsers (bilingual, MRZ, DL, etc.)
│   │   ├── model_loader.py       # Model download/cache (future use)
│   │   └── preprocessor.py       # Image preprocessing pipeline
│   ├── models/
│   │   ├── database.py           # Supabase client singleton
│   │   ├── db_models.py          # SQLAlchemy ORM models
│   │   └── schemas.py            # Pydantic request/response schemas
│   ├── routers/
│   │   ├── kyc.py                # /kyc/verify, /kyc/batch (main pipeline)
│   │   ├── sandbox.py            # /sandbox/verify (mock data)
│   │   ├── verifications.py      # /verifications (list + detail)
│   │   ├── audit.py              # /audit (get + pdf export)
│   │   ├── admin.py              # /account (keys, usage, profile)
│   │   └── auth.py               # /auth (signup, login)
│   ├── services/
│   │   ├── audit_writer.py       # Audit record creation (append-only)
│   │   ├── classifier.py         # Document type classification
│   │   ├── email_service.py      # Usage alert emails
│   │   ├── extractor.py          # Field extraction + confidence distribution
│   │   ├── fraud_detector.py     # Forgery detection heuristics
│   │   ├── storage.py            # Supabase Storage upload
│   │   └── validator.py          # Field validation rules per doc type
│   └── utils/
│       ├── error_utils.py        # Standard error response helpers
│       ├── id_generator.py       # Verification/audit ID generation
│       └── image_utils.py        # Base64 conversion, format detection, file validation
├── dashboard/                    # Next.js 16 dashboard
│   ├── src/
│   │   ├── app/
│   │   │   ├── globals.css       # Design tokens, Tailwind v4 theme
│   │   │   ├── layout.tsx        # Root layout
│   │   │   ├── dashboard/
│   │   │   │   ├── layout.tsx    # Dashboard layout (sidebar + header)
│   │   │   │   ├── overview/     # KPI cards, usage bar, recent verifications
│   │   │   │   ├── verify/       # Split-panel verify page (upload + pipeline + results)
│   │   │   │   ├── batch/        # Multi-file batch verification
│   │   │   │   ├── verifications/# Verification history table + detail modal
│   │   │   │   ├── audit/        # Audit record search + display
│   │   │   │   ├── settings/     # API key management, profile, team
│   │   │   │   └── components/
│   │   │   │       └── ui/       # Card, Badge, StatusDot, Pipeline primitives
│   │   │   ├── login/            # Email login page
│   │   │   └── signup/           # Registration page
│   │   └── lib/
│   │       ├── api.ts            # API client (all backend calls)
│   │       └── auth.tsx          # Auth context provider (apiKey + JWT)
│   ├── .env.local                # Next.js env vars
│   └── package.json
├── tests/                        # 69 pytest tests
│   ├── test_integration.py       # End-to-end API tests
│   ├── test_extractor.py         # Field extraction + confidence tests
│   ├── test_classifier.py        # Document type classification tests
│   ├── test_fraud_detector.py    # Forgery detection tests
│   ├── test_validator.py         # Validation rule tests
│   ├── test_preprocessor.py      # Image preprocessing tests
│   ├── test_image_utils.py       # Image utility tests
│   ├── test_id_generator.py      # ID format tests
│   └── test_auth.py              # Auth middleware tests
├── supabase/migrations/          # Database schema migrations
├── training/                     # ML training scripts (future use)
├── scripts/                      # Utility scripts
├── docker/                       # Local Docker Compose (PostgreSQL + Redis)
├── Dockerfile                    # Railway container image
├── railway.json                  # Railway deployment config
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment variable template
└── PRD.md                        # Full Product Requirements Document
```

---

## Local Development Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker Desktop
- LM Studio (for real OCR) OR use sandbox mode
- A Supabase account (free tier)
- An Upstash Redis account (free tier)

### Step 1: Clone & Install

```bash
git clone <repo-url>
cd verifyng

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt
```

### Step 2: Start Dependencies

```bash
docker compose -f docker/docker-compose.yml up -d
```

This starts PostgreSQL on port 5432 and Redis on port 6379. If you're using Supabase (production-like), you can skip this step and connect directly to your Supabase project.

### Step 3: Environment Variables

```bash
cp .env.example .env
```

Fill in `.env` with your Supabase project credentials, Upstash Redis credentials, and LM Studio URL.

Minimum required for sandbox-only mode:
```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key
UPSTASH_REDIS_REST_URL=https://your-redis.upstash.io
UPSTASH_REDIS_REST_TOKEN=your-redis-token
```

If running OCR locally:
```
LM_STUDIO_URL=http://localhost:1234/v1
LM_STUDIO_MODEL=ath-maas_ovisocr2
```

### Step 4: Set Up Database

Run the database migrations against your Supabase project:

```bash
# Using Supabase CLI (if you have it)
supabase db push

# OR manually copy/paste the SQL from supabase/migrations/001_initial_schema.sql
# and supabase/migrations/002_multi_tenant_auth.sql into Supabase SQL Editor
```

Or run the Python setup script:
```bash
python scripts/setup_supabase.py
```

### Step 5: Start the API

```bash
uvicorn api.main:app --reload --port 8000
```

Verify it's running:
```bash
curl http://localhost:8000/health
# {"status":"ok","models_loaded":true,"version":"1.0.0"}
```

### Step 6: Set Up LM Studio (for real OCR)

1. Download LM Studio from [lmstudio.ai](https://lmstudio.ai)
2. Load the OvisOCR2 model (`ath-maas_ovisocr2` or any multimodal vision model)
3. Start the local inference server on port 1234
4. Update `LM_STUDIO_URL` in `.env` if needed

If running remotely, expose LM Studio via Cloudflare tunnel:
```bash
# Install cloudflared
brew install cloudflare/cloudflare/cloudflared

# Run tunnel
cloudflared tunnel --url http://localhost:1234
```

Update `LM_STUDIO_URL` to the tunnel URL (e.g., `https://used-doctor-catalyst-swing.trycloudflare.com/v1`).

### Step 7: Set Up Dashboard

```bash
cd dashboard
npm install
```

Create `dashboard/.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
```

Start the dev server:
```bash
npm run dev
```

Dashboard runs at `http://localhost:3000`.

### Running with Only Sandbox (No OCR)

If you don't have LM Studio running, toggle sandbox mode in the dashboard or call `/sandbox/verify` directly. Sandbox returns mock data for all supported document types without any real OCR.

---

## Running Tests

```bash
# Activate virtual environment
source venv/bin/activate

# Run all 69 tests
pytest tests/ -v

# Run specific test file
pytest tests/test_integration.py -v

# Run with coverage
pytest tests/ --cov=api --cov-report=term
```

---

## Deployment

### API (Railway)

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login and link
railway login
railway link

# Deploy
railway up --service verify-api
```

The Dockerfile uses `python:3.11-slim` and runs `uvicorn api.main:app --host 0.0.0.0 --port $PORT --workers 2`.

Health check: `GET /health` at the deployed URL.

### Dashboard (Vercel)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
cd dashboard
vercel --prod
```

Set `NEXT_PUBLIC_API_URL` to the Railway API URL and `NEXT_PUBLIC_SUPABASE_URL` + `NEXT_PUBLIC_SUPABASE_ANON_KEY` in Vercel environment variables.

### LM Studio Tunnel

The OCR model runs on a local laptop and is exposed via Cloudflare tunnel:

```bash
cloudflared tunnel --url http://localhost:1234
```

Update the Railway environment variable `LM_STUDIO_URL` to point to the Cloudflare tunnel URL. The tunnel must be active for live OCR to work. If the tunnel is down, use sandbox mode.

---

## Environment Variables

See `.env.example` for the full list with descriptions.

### API Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SUPABASE_URL` | ✅ | — | Supabase project URL |
| `SUPABASE_ANON_KEY` | ✅ | — | Supabase anon/public key |
| `SUPABASE_SERVICE_KEY` | ✅ | — | Supabase service role key |
| `UPSTASH_REDIS_REST_URL` | ✅ | — | Upstash Redis REST URL |
| `UPSTASH_REDIS_REST_TOKEN` | ✅ | — | Upstash Redis REST token |
| `SECRET_KEY` | ✅ | — | 64-char random string |
| `LM_STUDIO_URL` | ⚠️ | `http://localhost:1234/v1` | LM Studio server URL |
| `LM_STUDIO_MODEL` | ⚠️ | `ath-maas_ovisocr2` | Model name in LM Studio |
| `SENTRY_DSN` | ❌ | — | Sentry error tracking DSN |

### Dashboard Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `NEXT_PUBLIC_API_URL` | ✅ | Backend API URL |
| `NEXT_PUBLIC_SUPABASE_URL` | ✅ | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | ✅ | Supabase anon key |

---

## Database Schema

### Tables

**customers** — tenants/accounts. Each customer has a plan, quota, and usage tracking.

**api_keys** — API keys hashed with SHA-256. Linked to customers. Can be live or test environment.

**verifications** — every verification result. Stores extracted fields, fraud signals, processing time, image storage path.

**audit_records** — immutable append-only records for compliance. Never updated or deleted. Contains a snapshot of extracted fields and validation at time of verification.

**usage_events** — billing events (prepared for future Paystack integration).

### Key Design Decisions

- `audit_records` is **append-only** — no UPDATE or DELETE allowed
- `document_image_path` stores the Supabase Storage path for the original uploaded image
- `manual_review_flag` and related fields are prepared for the manual review feature
- All IDs use ULID format (`vrf_...`, `aud_...`) for sortability and collision resistance

---

## Dashboard

The dashboard is a Next.js 16 application with Tailwind CSS v4 and Framer Motion animations.

### Pages

| Page | Route | Description |
|------|-------|-------------|
| Overview | `/dashboard/overview` | KPI cards (verifications, fraud rate, documents), usage bar chart, recent activity |
| Verify | `/dashboard/verify` | Upload document → animated pipeline → results with score cards + fields table |
| Batch | `/dashboard/batch` | Upload up to 3 documents, run batch verification |
| Verifications | `/dashboard/verifications` | Search/filter verification history, click for detail modal |
| Audit | `/dashboard/audit` | Search audit records by ID, view/download immutable records |
| Settings | `/dashboard/settings` | Create/revoke API keys, view profile, team members, API base URL |

### Auth Flow

1. User signs up via email/password → Supabase Auth creates user
2. Auto-provisioned: customer record + test API key created
3. User can create additional API keys (live/test) in Settings
4. All API calls go through `useAuth()` context which provides either JWT or API key

---

## Roadmap

### Delivered (Phases 0-3)

- ✅ FastAPI skeleton with `/health` endpoint
- ✅ Full verification pipeline (preprocess → OCR → classify → fraud → validate → audit)
- ✅ Bilingual OCR parser (English/French passport format)
- ✅ MRZ parser (ICAO standard)
- ✅ Driver's Licence parser (Nigerian format)
- ✅ 17 supported document types with field patterns
- ✅ Fraud detection (Laplacian variance, confidence analysis)
- ✅ Field validation (format, expiry, age)
- ✅ API key authentication (live/test environments)
- ✅ JWT authentication (Supabase Auth email login)
- ✅ Rate limiting (Redis-backed)
- ✅ Quota enforcement with email alerts
- ✅ Immutable audit records
- ✅ Sandbox mode (mock responses)
- ✅ Batch verification (up to 3 docs)
- ✅ Image storage to Supabase Storage (background upload)
- ✅ Dashboard with 6 pages
- ✅ Sentry error monitoring
- ✅ Railway deployment
- ✅ Vercel deployment
- ✅ GitHub Actions CI
- ✅ Postman collection

### In Progress / Next

- [ ] **PVC/Voter's Card support** — full parser, validator, mock data
- [ ] **Webhooks** — POST verification results to customer URLs
- [ ] **Manual review UI** — compliance team inspects flagged docs, overrides results
- [ ] **MRZ deep validation** — ICAO checksum verification

### Phase 4 — Scale & Moat Deepening

- [ ] KYB module (CAC certificate + CO7 extraction)
- [ ] BVN cross-reference (NIBSS agreement)
- [ ] Facial matching (selfie vs ID photo)
- [ ] Compliance report templates
- [ ] NDPA audit readiness pack
- [ ] Enterprise SLA tier
- [ ] Target: 30 paying customers, ₦5M MRR

---

## Recreating This Project

To build your own version of VerifyNG for a different country or use case:

1. **Fork or copy** the repository structure
2. **Set up Supabase** — create a project, run the migrations, create storage buckets (`document_images`, `model-weights`)
3. **Choose your OCR engine** — the project currently uses LM Studio with OvisOCR2. You can:
   - Use a different LM Studio model (any vision-language model)
   - Swap in a cloud API (Google Vision, AWS Textract, Azure OCR)
   - Fine-tune Donut or a similar document-understanding model
4. **Write parsers** for your country's document formats — add to `api/ml/llm_ocr.py`
5. **Add field validation rules** in `api/services/validator.py`
6. **Set up Railway + Vercel** — deploy API and dashboard
7. **Configure auth** — update `.env` with your Supabase project creds
8. **Remove/add document types** — update FIELD_PATTERNS in llm_ocr.py, DOC_TYPES in dashboard, and mock responses in sandbox.py

Key files to modify for a different country:
- `api/ml/llm_ocr.py` — document parsers and field patterns
- `api/services/validator.py` — validation rules per document type
- `api/services/classifier.py` — document type classification logic
- `api/routers/sandbox.py` — mock response data
- `dashboard/src/app/dashboard/verify/page.tsx` — DOC_TYPES array
- `.env.example` — update defaults

---

## GitHub / Source

This project is **not currently published on GitHub**. The codebase exists locally at `/Users/Adegoke/Documents/verifyng/` and is deployed directly from the local directory to Railway and Vercel.

To publish to GitHub:

```bash
cd /Users/Adegoke/Documents/verifyng
git init
git add .
git commit -m "Initial commit: VerifyNG identity verification platform"
gh repo create verifyng --public --source=. --remote=origin --push
```

Make sure `.env` is in `.gitignore` before committing (it already is).

---

## License

Proprietary — Quick Microfinance Bank / VerifyNG. All rights reserved.
