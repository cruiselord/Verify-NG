# VerifyNG — Complete Pre-Build Starter Kit
# Everything You Need Before You Open Claude Code

---

## Overview

This document tells you **exactly what to do, in order, before you write a single line of code.**
It covers: accounts to create, tools to install, files to prepare, and the exact prompts to give Claude Code.

Estimated pre-build setup time: **3–4 hours** (most of it is waiting for accounts to provision).

---

## PART 1 — ACCOUNTS TO CREATE

Do these first. Some require email verification and can take time.

### 1. GitHub
- Go to github.com and create a free account if you don't have one
- Create a **new private repository** called `verifing`
- Do NOT initialise with README — Claude Code will do this
- Copy the repo URL: `https://github.com/YOUR_USERNAME/verifing.git`

### 2. Supabase (Database + File Storage)
- Go to supabase.com → Sign up free
- Create a **new project**: Name it `verifing-prod`
- Choose region: **EU West** (closest to Nigeria with acceptable latency; Nigerian region not yet available)
- Set a strong database password — **save this, you'll need it**
- After project creates (~2 min), go to: **Settings → API**
- Copy and save:
  - `Project URL` (looks like: `https://xxxxxxxxxxx.supabase.co`)
  - `anon public` key
  - `service_role` key (**keep secret — this bypasses RLS**)
- Go to: **Settings → Database → Connection string** → copy the `URI` format
  - It looks like: `postgresql://postgres:[PASSWORD]@db.xxx.supabase.co:5432/postgres`

### 3. Railway (API Hosting)
- Go to railway.app → Sign up with GitHub
- Create a **New Project** → name it `verifing-api`
- You don't need to deploy yet — just have the project ready
- Copy your Railway project ID from the URL

### 4. Upstash (Redis for Rate Limiting)
- Go to upstash.com → Sign up free
- Create a **new Redis database**: Name it `verifing-redis`, region `EU-West-1`
- After creation, go to database details page
- Copy: `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN`

### 5. Vercel (Dashboard Frontend Hosting)
- Go to vercel.com → Sign up with GitHub (free)
- You don't need to create a project yet — just have the account

### 6. Sentry (Error Monitoring)
- Go to sentry.io → Sign up free
- Create a **new project**: Platform = Python, Project name = `verifing-api`
- Copy your `DSN` key (looks like: `https://xxxxx@o123456.ingest.sentry.io/789`)

### 7. Paystack (Billing — can do later in Phase 3)
- Go to paystack.com → Create a business account
- You won't need this until Phase 3 but registering now avoids delays
- Complete KYB so your business account is verified

---

## PART 2 — LOCAL TOOLS TO INSTALL

Run these in order on your machine.

### Step 1: Python 3.11
```bash
# Check if you have it
python --version

# If not, download from python.org/downloads
# Or use pyenv (recommended):
curl https://pyenv.run | bash
pyenv install 3.11.9
pyenv global 3.11.9
```

### Step 2: Node.js 20 (for dashboard)
```bash
# Check if you have it
node --version

# If not, install via nvm:
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
nvm install 20
nvm use 20
```

### Step 3: Git
```bash
git --version
# If not installed: https://git-scm.com/downloads
```

### Step 4: Docker Desktop
- Download from docker.com/products/docker-desktop
- This runs your local PostgreSQL and Redis during development
- After install, confirm: `docker --version`

### Step 5: Claude Code
```bash
npm install -g @anthropic/claude-code
claude --version
# Login with your Anthropic account
claude auth login
```

### Step 6: Useful CLI Tools
```bash
# Supabase CLI (to run migrations locally)
npm install -g supabase

# Railway CLI (to deploy from terminal)
npm install -g @railway/cli
railway login

# httpie (better than curl for API testing)
pip install httpie
```

---

## PART 3 — FILES TO CREATE BEFORE CLAUDE CODE

You need to create these files **manually** before you run Claude Code.
These files tell Claude Code what it's building, how it should behave, and what your environment looks like.

---

### FILE 1: `CLAUDE.md`  ← THE MOST IMPORTANT FILE

This is Claude Code's operating manual for your project. Create this at the **root of your project folder**.
Claude Code reads this automatically at the start of every session.

```markdown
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
```

---

### FILE 2: `.env.example`

This goes in the root of your project. It shows what environment variables exist
without revealing real values.

```bash
# ========================================
# VerifyNG Environment Variables
# Copy this to .env and fill in real values
# NEVER commit .env to git
# ========================================

# --- Application ---
APP_ENV=development                          # development | production | test
APP_NAME=VerifyNG
APP_VERSION=1.0.0
SECRET_KEY=replace-with-random-64-char-string

# --- Database (Supabase PostgreSQL) ---
DATABASE_URL=postgresql://postgres:PASSWORD@db.YOURPROJECT.supabase.co:5432/postgres
SUPABASE_URL=https://YOURPROJECT.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# --- Redis (Upstash) ---
UPSTASH_REDIS_REST_URL=https://YOUR-REDIS.upstash.io
UPSTASH_REDIS_REST_TOKEN=AXXXxxxxxxxxxxxxxxxxxxxxxxxx

# --- ML Models ---
MODEL_DIR=./api/ml/weights
DONUT_BASE_MODEL=naver-clova-ix/donut-base
FRAUD_MODEL_FILENAME=fraud_detector_v1.pth
CLASSIFIER_MODEL_FILENAME=doc_classifier_v1.pth
INFERENCE_DEVICE=cpu                         # cpu | cuda (use cpu unless you have GPU)
MIN_CLASSIFIER_CONFIDENCE=0.80
LOW_FIELD_CONFIDENCE_THRESHOLD=0.70

# --- Image Processing ---
MAX_IMAGE_SIZE_MB=10
MIN_IMAGE_DIMENSION=300
TARGET_IMAGE_WIDTH=960
TARGET_IMAGE_HEIGHT=1280

# --- API ---
API_RATE_LIMIT_STARTER=10                   # requests per minute
API_RATE_LIMIT_GROWTH=60
API_RATE_LIMIT_SCALE=300

# --- Document Storage ---
DOCUMENT_BUCKET=verification-images
MODEL_BUCKET=model-weights
DOCUMENT_RETENTION_DAYS=90

# --- Monitoring ---
SENTRY_DSN=https://XXXXXX@o000000.ingest.sentry.io/000000

# --- Feature Flags ---
FRAUD_DETECTION_ENABLED=true
KYB_ENABLED=false
SANDBOX_MODE=false
```

---

### FILE 3: `requirements.txt`

```txt
# Web Framework
fastapi==0.111.0
uvicorn[standard]==0.30.1
python-multipart==0.0.9       # For file upload support

# Database
sqlalchemy==2.0.30
psycopg2-binary==2.9.9
alembic==1.13.1               # Migrations (alternative to supabase CLI)
supabase==2.4.6               # Supabase Python client

# Cache / Rate Limiting
upstash-redis==1.1.0

# ML & Vision
torch==2.3.0                  # PyTorch (CPU version — pip install torch --index-url https://download.pytorch.org/whl/cpu)
torchvision==0.18.0
transformers==4.41.2          # HuggingFace Transformers (includes Donut)
datasets==2.19.2              # HuggingFace Datasets (for training)
sentencepiece==0.2.0          # Required by Donut tokenizer
timm==1.0.3                   # PyTorch image models (MobileNetV3, ResNet)
accelerate==0.30.1            # HuggingFace Accelerate (training)

# Image Processing
opencv-python-headless==4.9.0.80   # OpenCV (headless = no GUI, lighter)
Pillow==10.3.0                     # Image manipulation
numpy==1.26.4

# Data Validation
pydantic==2.7.1
pydantic-settings==2.3.1      # For settings management from .env

# Authentication & Security
python-jose[cryptography]==3.3.0   # JWT
passlib[bcrypt]==1.7.4             # Password / API key hashing
python-dotenv==1.0.1

# Utilities
ulid-py==1.1.0                # ULID generation for IDs (ver_, aud_ prefixes)
httpx==0.27.0                 # Async HTTP client
python-dateutil==2.9.0        # Date parsing

# PDF Handling (for PDF input)
pdf2image==1.17.0             # Convert PDF page to image (requires poppler)
pypdf==4.2.0

# Monitoring
sentry-sdk[fastapi]==2.4.0

# Testing
pytest==8.2.2
pytest-asyncio==0.23.7
httpx==0.27.0                 # For TestClient
pytest-cov==5.0.0
```

---

### FILE 4: `docker-compose.yml` (for local development only)

```yaml
version: "3.9"

services:
  postgres:
    image: postgres:16-alpine
    container_name: verifing-postgres
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: localdevpassword
      POSTGRES_DB: verifing
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: verifing-redis
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

volumes:
  postgres_data:
```

---

### FILE 5: `.gitignore`

```gitignore
# Python
__pycache__/
*.py[cod]
*.pyo
*.pyd
.Python
*.egg-info/
dist/
build/
*.egg
.pytest_cache/
.coverage
htmlcov/
.mypy_cache/

# Environment
.env
.env.local
.env.production
.env.*.local

# ML Model Weights (too large for git)
api/ml/weights/
*.pth
*.pt
*.bin
*.safetensors

# Training data (sensitive)
training/datasets/images/
training/datasets/labels/

# Temp files
/tmp/
*.tmp

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Node (for dashboard)
dashboard/node_modules/
dashboard/.next/
dashboard/.vercel/

# Docker
docker/volumes/

# Logs
*.log
logs/
```

---

### FILE 6: `supabase/migrations/001_initial_schema.sql`

This creates your entire database in one migration.

```sql
-- =============================================
-- VerifyNG Initial Database Schema
-- Migration: 001_initial_schema
-- =============================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- =============================================
-- CUSTOMERS TABLE
-- =============================================
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    plan_id VARCHAR(50) NOT NULL DEFAULT 'starter',
    monthly_quota INTEGER NOT NULL DEFAULT 1000,
    current_month_usage INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================
-- API KEYS TABLE
-- =============================================
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) UNIQUE NOT NULL,
    key_prefix VARCHAR(20) NOT NULL,
    name VARCHAR(100),
    environment VARCHAR(10) NOT NULL DEFAULT 'live' CHECK (environment IN ('live', 'test')),
    is_active BOOLEAN NOT NULL DEFAULT true,
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at TIMESTAMPTZ,
    CONSTRAINT chk_prefix_format CHECK (key_prefix LIKE 'vng_%')
);

-- =============================================
-- VERIFICATIONS TABLE
-- =============================================
CREATE TABLE verifications (
    id VARCHAR(30) PRIMARY KEY,
    customer_id UUID NOT NULL REFERENCES customers(id),
    api_key_id UUID REFERENCES api_keys(id),
    reference_id VARCHAR(255),
    document_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('COMPLETED', 'FAILED', 'FLAGGED', 'PENDING')),
    is_authentic BOOLEAN,
    authentication_score DECIMAL(4,3),
    authentication_status VARCHAR(20) CHECK (authentication_status IN ('AUTHENTIC', 'SUSPICIOUS', 'LIKELY_FORGED')),
    extracted_fields JSONB,
    validation_result JSONB,
    fraud_signals JSONB,
    fraud_check_result JSONB,
    manual_review_flag BOOLEAN NOT NULL DEFAULT FALSE,
    manual_review_reason TEXT,
    manual_review_by UUID,
    manual_review_at TIMESTAMPTZ,
    processing_time_ms INTEGER,
    image_storage_path VARCHAR(500),
    model_version VARCHAR(20),
    error_code VARCHAR(50),
    error_message TEXT,
    requesting_ip VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================
-- AUDIT RECORDS TABLE (IMMUTABLE — NEVER UPDATE)
-- =============================================
CREATE TABLE audit_records (
    id VARCHAR(30) PRIMARY KEY,
    verification_id VARCHAR(30) REFERENCES verifications(id),
    customer_id UUID NOT NULL REFERENCES customers(id),
    customer_name VARCHAR(255) NOT NULL,
    document_type VARCHAR(50) NOT NULL,
    is_authentic BOOLEAN,
    authentication_status VARCHAR(20),
    extracted_fields_snapshot JSONB,
    validation_snapshot JSONB,
    requesting_ip VARCHAR(45),
    api_key_prefix VARCHAR(20),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    -- NO updated_at — this table is append-only
    -- Rows must NEVER be updated or deleted
);

-- =============================================
-- USAGE EVENTS TABLE (BILLING)
-- =============================================
CREATE TABLE usage_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id),
    verification_id VARCHAR(30),
    event_type VARCHAR(50) NOT NULL,
    billable BOOLEAN NOT NULL DEFAULT TRUE,
    period_month DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================
-- INDEXES
-- =============================================
CREATE INDEX idx_verifications_customer_id ON verifications(customer_id);
CREATE INDEX idx_verifications_created_at ON verifications(created_at DESC);
CREATE INDEX idx_verifications_status ON verifications(status);
CREATE INDEX idx_verifications_reference_id ON verifications(reference_id) WHERE reference_id IS NOT NULL;
CREATE INDEX idx_verifications_document_type ON verifications(document_type);
CREATE INDEX idx_audit_records_customer_id ON audit_records(customer_id);
CREATE INDEX idx_audit_records_created_at ON audit_records(created_at DESC);
CREATE INDEX idx_usage_events_customer_period ON usage_events(customer_id, period_month);
CREATE INDEX idx_api_keys_key_hash ON api_keys(key_hash);
CREATE INDEX idx_api_keys_customer_id ON api_keys(customer_id);

-- =============================================
-- UPDATED_AT TRIGGER
-- =============================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER customers_updated_at
    BEFORE UPDATE ON customers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- =============================================
-- ROW LEVEL SECURITY
-- =============================================
-- RLS is ENABLED. Service role key bypasses RLS.
-- Anon key cannot access any table directly.
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE verifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_events ENABLE ROW LEVEL SECURITY;

-- Only service role can access all rows (API backend uses service role key)
-- No public policies needed — all access is through the API backend
```

---

## PART 4 — FOLDER STRUCTURE TO CREATE MANUALLY

Before running Claude Code, create this empty folder structure.
Claude Code will fill in the files.

```bash
mkdir -p verifing/api/routers
mkdir -p verifing/api/services
mkdir -p verifing/api/models
mkdir -p verifing/api/ml/weights
mkdir -p verifing/api/middleware
mkdir -p verifing/api/utils
mkdir -p verifing/training/datasets
mkdir -p verifing/dashboard
mkdir -p verifing/supabase/migrations
mkdir -p verifing/tests
mkdir -p verifing/docker

# Create placeholder files so git tracks empty folders
touch verifing/api/ml/weights/.gitkeep
touch verifing/training/datasets/.gitkeep
```

Then place the files you've already created:
```bash
cp CLAUDE.md verifing/
cp .env.example verifing/
cp requirements.txt verifing/
cp docker-compose.yml verifing/
cp .gitignore verifing/
cp PRD.md verifing/
mkdir -p verifing/supabase/migrations
cp 001_initial_schema.sql verifing/supabase/migrations/
```

---

## PART 5 — INITIALISE THE PROJECT

Run these in order once your files are in place.

```bash
# 1. Enter project folder
cd verifing

# 2. Initialise git
git init
git add .
git commit -m "chore: project setup — skeleton, PRD, CLAUDE.md, schema"
git remote add origin https://github.com/YOUR_USERNAME/verifing.git
git push -u origin main

# 3. Create Python virtual environment
python -m venv venv
source venv/bin/activate         # Mac/Linux
# venv\Scripts\activate          # Windows

# 4. Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 5. Copy .env.example to .env and fill in your real values
cp .env.example .env
# Open .env in a text editor and fill in your Supabase, Upstash, Sentry keys

# 6. Start local database + redis
docker-compose up -d

# 7. Run the database migration locally (optional — will also run against Supabase)
# Against local postgres:
psql postgresql://postgres:localdevpassword@localhost:5432/verifing \
  -f supabase/migrations/001_initial_schema.sql

# Against Supabase (production):
supabase login
supabase link --project-ref YOUR_SUPABASE_PROJECT_ID
supabase db push
```

---

## PART 6 — THE CLAUDE CODE PROMPTS

These are the exact prompts to give Claude Code, in order, per phase.

### How Claude Code Works
- Open your terminal in the `verifing/` folder
- Run: `claude`
- Claude Code reads `CLAUDE.md` automatically
- Give it one focused task at a time (not everything at once)
- After each task, review the code before asking for the next

---

### PROMPT SET 1 — Phase 0: Core Skeleton

Run these prompts one at a time, review output before moving to next.

**Prompt 1.1 — Config and Settings:**
```
Read CLAUDE.md and PRD.md first.

Create api/config.py — a Pydantic Settings class that loads all environment variables 
from .env.example. Every variable in .env.example must map to a typed field in the 
Settings class. Use pydantic-settings BaseSettings. Export a single `settings` instance.
```

**Prompt 1.2 — FastAPI App Entry Point:**
```
Read CLAUDE.md. 

Create api/main.py — the FastAPI application entry point. It must:
1. Use the lifespan context manager (not @app.on_event which is deprecated)
2. In lifespan startup: log "Starting VerifyNG API", load model stubs (placeholders for now — 
   just log "Loading models..." and set app.state.models_loaded = True)
3. Add CORS middleware (allow all origins for now, we'll restrict in production)
4. Include routers from api/routers/ (create stub routers for kyc, audit, admin)
5. Mount the /health endpoint that returns {"status": "ok", "models_loaded": bool, "version": str}
6. Add Sentry initialisation (using settings.SENTRY_DSN)

Create api/routers/kyc.py, api/routers/audit.py, api/routers/admin.py as STUB files 
with placeholder endpoints only — no logic yet.

Test: running `uvicorn api.main:app --reload` should start with no errors 
and GET /health should return 200.
```

**Prompt 1.3 — Database Models:**
```
Read CLAUDE.md and the database schema in supabase/migrations/001_initial_schema.sql.

Create api/models/db_models.py using SQLAlchemy 2.0 ORM (declarative style).
Create a class for each table: Customer, ApiKey, Verification, AuditRecord, UsageEvent.
Match every column exactly as defined in the migration file.
The AuditRecord model must have a class-level comment: "THIS TABLE IS APPEND-ONLY. NEVER UPDATE OR DELETE."

Create api/models/database.py with the async SQLAlchemy engine setup and get_db dependency.
Use asyncpg as the async driver (add it to requirements.txt).
Use settings.DATABASE_URL from config.py.
```

**Prompt 1.4 — Pydantic Request/Response Schemas:**
```
Read PRD.md Section 10.3 — specifically the JSON response examples for POST /kyc/verify.

Create api/models/schemas.py with Pydantic v2 models for:
- KYCVerifyRequest (both base64 and multipart approaches — use Union type)
- ExtractedField (value: str, confidence: float)
- ValidationCheck (passed: bool, detail: Optional[str])
- ValidationResult (all_valid: bool, checks: dict, warnings: list[str])
- FraudCheckResult (status: str, score: float, signals_detected: list, manual_review_recommended: bool)
- KYCVerifyResponse (full response as shown in PRD section 10.3)
- ErrorDetail (code: str, message: str, http_status: int)
- ErrorResponse (error: ErrorDetail)
- UsageStats (plan: str, monthly_quota: int, used: int, remaining: int, reset_date: date)

Use field validators where appropriate (e.g. confidence must be 0.0–1.0, score must be 0.0–1.0).
```

**Prompt 1.5 — API Key Authentication:**
```
Read CLAUDE.md rules about authentication.

Create api/middleware/auth.py:
1. A function `hash_api_key(raw_key: str) -> str` using bcrypt
2. A function `verify_api_key(raw_key: str, stored_hash: str) -> bool`
3. A function `generate_api_key(environment: str) -> tuple[str, str]` that:
   - Generates a cryptographically random key
   - Prefixes with "vng_live_" or "vng_test_" based on environment
   - Returns (raw_key, hashed_key) — raw shown once to user, hash stored in DB
4. A FastAPI dependency `get_current_customer` that:
   - Reads Authorization: Bearer {key} header
   - Looks up the key hash in the api_keys table
   - Returns the Customer if found and active
   - Raises HTTPException(401) with error code AUTH_KEY_INVALID if not found
   - Raises HTTPException(401) with error code AUTH_KEY_EXPIRED if revoked
   - Updates api_keys.last_used_at on each successful auth

Write unit tests in tests/test_auth.py covering: valid key, invalid key, revoked key, missing header.
```

**Prompt 1.6 — Rate Limiting:**
```
Create api/middleware/rate_limiter.py using Upstash Redis.

Implement a FastAPI dependency `check_rate_limit` that:
1. Reads the customer's plan from their Customer record
2. Looks up the rate limit for their plan from settings (STARTER: 10/min, GROWTH: 60/min, SCALE: 300/min)
3. Uses Redis with a sliding window counter keyed by: "rate:{customer_id}:{minute_timestamp}"
4. If limit exceeded: raise HTTPException(429) with error code RATE_LIMIT_EXCEEDED 
   and Retry-After header set to seconds until next minute
5. Sets key TTL to 90 seconds (slight overlap to avoid edge cases)

Write unit tests in tests/test_rate_limiter.py.
```

**Prompt 1.7 — Image Pre-processing Pipeline:**
```
Read PRD.md Section 9.5 for the pre-processing pipeline specification.

Create api/ml/preprocessor.py with:
1. `class ImageQualityError(Exception)` — raised when image doesn't meet quality thresholds
2. `def load_image_from_bytes(image_bytes: bytes) -> np.ndarray` 
   - Supports JPEG, PNG
   - Raises ImageQualityError if image is below MIN_IMAGE_DIMENSION
3. `def load_image_from_pdf(pdf_bytes: bytes) -> np.ndarray`
   - Converts first page of PDF to image using pdf2image
4. `def correct_exif_orientation(image: np.ndarray) -> np.ndarray`
5. `def auto_deskew(image: np.ndarray) -> np.ndarray`
   - Use Hough line transform to detect skew angle
   - Correct rotation up to ±15 degrees
   - If skew > 15 degrees, return image unchanged (might be a different orientation)
6. `def enhance_contrast(image: np.ndarray) -> np.ndarray`
   - Apply CLAHE as described in PRD
7. `def resize_for_model(image: np.ndarray, target_w: int, target_h: int) -> np.ndarray`
8. `def preprocess(image_bytes: bytes, is_pdf: bool = False) -> np.ndarray`
   - Master pipeline: load → orient → deskew → enhance → resize
   - This is the only function routers should call

Create api/utils/image_utils.py with:
- `def image_to_base64(image: np.ndarray) -> str`
- `def base64_to_image(b64_string: str) -> bytes`
- `def validate_file_size(file_bytes: bytes, max_mb: int) -> bool`
- `def get_file_format(file_bytes: bytes) -> str` — detect from magic bytes, not filename

Write unit tests in tests/test_preprocessor.py using the test images in tests/fixtures/.
(Create tests/fixtures/ with placeholder 1x1 px test images for now.)
```

**Prompt 1.8 — ULID Generator and Audit Writer:**
```
Create api/utils/id_generator.py:
- `def generate_verification_id() -> str` — returns "ver_" + ULID (e.g. ver_01J4X8Y9Z2ABC123)
- `def generate_audit_id() -> str` — returns "aud_" + ULID

Create api/services/audit_writer.py:
- `async def create_audit_record(db, verification: Verification, customer: Customer) -> AuditRecord`
  - Creates an audit record from a completed verification
  - Captures all required fields as defined in PRD Section 13.2
  - Returns the created AuditRecord
  - This function must NEVER raise an exception — if audit write fails, log the error 
    but do not fail the verification response (audit failure is a background concern,
    not a user-facing error)
```

**Prompt 1.9 — Wire Up /kyc/verify Stub:**
```
Read PRD.md Section 10.3 for the /kyc/verify endpoint specification.

Update api/routers/kyc.py to implement POST /kyc/verify as a STUB that:
1. Requires API key auth (use get_current_customer dependency)
2. Requires rate limit check (use check_rate_limit dependency)
3. Accepts the request body as defined in KYCVerifyRequest schema
4. Runs the image through the pre-processing pipeline
5. Returns a MOCK response (hardcoded, not from ML model yet) in the exact format 
   defined in PRD Section 10.3
6. Creates a verification record in the database (status = COMPLETED, extracted_fields = mock data)
7. Creates an audit record (use create_audit_record)
8. Returns the full KYCVerifyResponse

This stub will be replaced with real ML inference in Phase 1.
The goal now is: end-to-end request → DB record → response works correctly.

Write integration tests in tests/test_kyc_router.py that:
- POST a test image to /kyc/verify with a valid API key → expect 200 + correct response shape
- POST without API key → expect 401
- POST with oversized image → expect 400 with IMAGE_TOO_LARGE code
- POST with invalid format → expect 400 with IMAGE_FORMAT_UNSUPPORTED
```

**Prompt 1.10 — Phase 0 Validation:**
```
Run all tests and confirm everything passes:
  pytest tests/ -v --tb=short

Then start the server:
  uvicorn api.main:app --reload

Test manually:
1. GET /health → should return {"status": "ok", "models_loaded": true, "version": "1.0.0"}
2. POST /kyc/verify with a test image and no auth → should return 401
3. Create an API key in the database directly (INSERT), then POST with that key → should return 200

Fix any failures before declaring Phase 0 complete.
Report: what passes, what fails, what needs attention.
```

---

### PROMPT SET 2 — Phase 1: ML Integration

Only start these after Phase 0 is fully passing.

**Prompt 2.1 — Document Type Classifier:**
```
Read PRD.md Section 9.2 for the document classifier specification.

Create api/ml/document_classifier.py:
1. `class DocumentClassifier` that loads a MobileNetV3 model from settings.MODEL_DIR
2. If the model weights file does not exist, download the base model from HuggingFace 
   (google/mobilenet_v3_small_1.0_224) and save it — we will fine-tune it later
3. `def classify(self, image: np.ndarray) -> tuple[str, float]` 
   — returns (document_type, confidence)
4. Document types as defined in PRD Section 9.2
5. If confidence < settings.MIN_CLASSIFIER_CONFIDENCE, return ("UNKNOWN", confidence)
6. Model must be loaded once and reused (not reloaded per call)

Create training/train_classifier.py — a training script that:
- Loads images from training/datasets/{doc_type}/ folders
- Fine-tunes MobileNetV3 on those classes
- Saves weights to api/ml/weights/doc_classifier_v1.pth
- Prints per-class accuracy at end of training
(We don't have training data yet but the script needs to be ready)
```

**Prompt 2.2 — Donut Field Extractor:**
```
Read PRD.md Sections 9.3 and 9.6 for the field extractor specification.

Create api/ml/donut_model.py:
1. `class DonutExtractor` that loads naver-clova-ix/donut-base from HuggingFace
2. `def extract(self, image: np.ndarray, document_type: str) -> dict` 
   — returns dict of {field_name: {value: str, confidence: float}}
3. Use the task prompt format defined in PRD Section 9.3
4. Parse the Donut output token sequence to JSON using processor.token2json()
5. Map raw Donut output to the standardised field names defined in PRD Section 21.2
6. Add per-field confidence scores (use token probability from the model's output scores)
7. Mark fields with confidence < LOW_FIELD_CONFIDENCE_THRESHOLD in the response

Create training/finetune_donut.py — fine-tuning script that:
- Loads images + JSON labels from training/datasets/{doc_type}/
- Fine-tunes Donut for one document type at a time
- Uses the task prompt format from PRD
- Saves fine-tuned weights to api/ml/weights/donut_{doc_type}_v1.pth
- Evaluates on validation split and prints field-level accuracy
```

**Prompt 2.3 — Fraud Detector:**
```
Read PRD.md Section 9.4 for the fraud detection specification.

Create api/ml/fraud_model.py:
1. `class FraudDetector` with two components:
   a. CNN classifier (ResNet-50 fine-tuned binary: AUTHENTIC / FORGED)
   b. OpenCV heuristics as defined in PRD Section 9.4

2. `def detect(self, image: np.ndarray) -> dict` returning:
   {
     "status": "AUTHENTIC" | "SUSPICIOUS" | "LIKELY_FORGED",
     "score": float,       # Combined fraud score 0.0–1.0
     "cnn_score": float,   # CNN component score
     "heuristic_score": float,   # Heuristic component score
     "signals_detected": list[str],  # Names of triggered heuristics
     "manual_review_recommended": bool
   }

3. Implement all heuristics from PRD:
   - image_sharpness (Laplacian variance)
   - color_consistency (histogram anomaly)
   - compression_artifact (JPEG block artifact density)
   - photo_boundary (edge consistency in photo area)
   - security_pattern (detect guilloche pattern presence — use template matching)

4. Combined score formula from PRD: 
   fraud_score = (cnn_score * 0.6) + (heuristic_score * 0.4)

5. Thresholds from PRD:
   < 0.3 → AUTHENTIC
   0.3–0.6 → SUSPICIOUS
   ≥ 0.6 → LIKELY_FORGED

6. If CNN weights don't exist yet, skip CNN component and use heuristics only 
   (set cnn_score = 0.0, weight everything to heuristics)
```

**Prompt 2.4 — Validator:**
```
Read PRD.md Sections 9.5, 10.3 (validation block in response), and 21.3 (validation rules).

Create api/services/validator.py:
1. All validation rules from PRD Appendix 21.3 implemented as functions
2. `def validate(extracted_fields: dict, document_type: str) -> ValidationResult`
   - Runs all rules applicable to the document_type
   - Returns ValidationResult with all_valid, checks dict, and warnings list
3. Validate:
   - NIN: 11 digits, numeric only
   - Passport number: regex A[0-9]{8}
   - DOB: valid date, person is ≥18
   - Expiry date: not expired
   - Gender: M or F only
   - Issue date: before today
   - Name fields: not empty, no numeric characters

Write unit tests in tests/test_validator.py covering:
- Valid NIN → passes
- NIN with 10 digits → fails with NIN_FORMAT_INVALID
- Expired passport → fails with DOCUMENT_EXPIRED
- Person under 18 → fails with AGE_REQUIREMENT_NOT_MET
```

**Prompt 2.5 — Wire ML Into /kyc/verify:**
```
Read CLAUDE.md and PRD.md Section 7.2 (the full verification flow).

Update api/routers/kyc.py to replace the mock response with the real pipeline:

1. Preprocess image (already done in Phase 0)
2. Run DocumentClassifier.classify() → get document_type + confidence
   - If UNKNOWN or confidence < threshold: return 422 DOC_TYPE_UNCLEAR
3. Run DonutExtractor.extract(image, document_type) → extracted_fields
4. Run FraudDetector.detect(image) → fraud_check_result
5. Run validate(extracted_fields, document_type) → validation_result
6. Set is_authentic based on fraud_check_result.status == "AUTHENTIC" AND validation_result.all_valid
7. Build the full KYCVerifyResponse
8. Save image to Supabase Storage (async, non-blocking)
9. Save Verification to DB
10. Save AuditRecord to DB
11. Increment customer.current_month_usage
12. Return response

Track total processing_time_ms from request receipt to response.
Log: verification_id, document_type, status, processing_time_ms — nothing else.
```

---

### PROMPT SET 3 — Phase 2: Dashboard

Start after Phase 1 is live and tested with Quick MFB pilot.

**Prompt 3.1 — Next.js Dashboard Setup:**
```
Create the Next.js 14 dashboard in the dashboard/ folder.

Requirements:
- Next.js 14 with App Router
- TypeScript
- Tailwind CSS
- shadcn/ui components
- Connect to the FastAPI backend at the URL in NEXT_PUBLIC_API_URL env var

Create these pages:
1. /login — API key entry form (no username/password, just API key)
2. /dashboard — Overview: total verifications, pass rate, flag rate, cost this month (KPI cards)
3. /dashboard/verifications — Table of verification history with filters (date, status, doc type)
4. /dashboard/verifications/[id] — Single verification detail view
5. /settings — API key management (list keys, create new, revoke)

Use the VerifyNG API you just built to populate all data.
Design should be professional and compliance-oriented — think: bank internal tool aesthetic.
Dark navy/white colour scheme. Clean, data-dense.
```

---

## PART 7 — TRAINING DATA PLAN

Claude Code can't help you here — this is a you task.

### What You Need Before Fine-Tuning

**Minimum viable training set for Phase 1:**
- 80 NIN slip images + JSON labels (50 train, 10 val, 20 test)
- 50 International Passport data page images + JSON labels
- 30 synthetic fake documents (for fraud detection training)

### How to Get Training Data

**Option A — Quick MFB Historical Data (Best)**
- Speak to Leticia
- Request 100-150 anonymised historical KYC document images (actual images submitted by customers)
- Ensure each image is paired with the manually-verified correct field values (your ground truth)
- Get sign-off from the MD on data use — document it formally
- Strip any metadata that identifies the specific customer before using for training

**Option B — Synthetic Data Generation (Backup)**

Create a script to generate synthetic NIN slips:
```python
# training/generate_synthetic_ids.py
# Generate fake-but-realistic NIN slips for training
# Use Pillow to create images that look like real NIN slips
# with varied fonts, rotations, lighting, and compression
```
This is less ideal but workable for initial model bootstrapping.

**Option C — Public Sources**
- Some research datasets include African ID documents — search HuggingFace datasets
- Be careful about licensing and privacy

### Ground Truth Label Format

For each image, create a JSON label file:
```json
{
  "image": "sample_001.jpg",
  "document_type": "NIN_SLIP",
  "fields": {
    "surname": "OLADELE",
    "firstname": "ADEGOKE",
    "middle_name": "SAMUEL",
    "nin": "12345678901",
    "date_of_birth": "1990-05-15",
    "gender": "M",
    "address": "12 Adeleke Crescent, Surulere, Lagos",
    "issue_date": "2015-03-10",
    "expiry_date": "2025-03-10"
  }
}
```

---

## PART 8 — PRE-BUILD CHECKLIST

Run through this before you type your first Claude Code prompt.

### Accounts
- [ ] GitHub account + private `verifing` repo created
- [ ] Supabase project created, URL + keys saved
- [ ] Railway project created
- [ ] Upstash Redis database created, URL + token saved
- [ ] Vercel account created
- [ ] Sentry project created, DSN saved

### Tools
- [ ] Python 3.11 installed and active (`python --version`)
- [ ] Node.js 20 installed (`node --version`)
- [ ] Docker Desktop running (`docker ps` returns no error)
- [ ] Claude Code installed (`claude --version`)
- [ ] Railway CLI installed and logged in (`railway whoami`)
- [ ] Supabase CLI installed (`supabase --version`)

### Files Created
- [ ] `CLAUDE.md` in project root (from Part 3, File 1)
- [ ] `.env.example` in project root (from Part 3, File 2) — with ALL keys blank
- [ ] `.env` in project root — with ALL keys filled in with real values
- [ ] `requirements.txt` in project root (from Part 3, File 3)
- [ ] `docker-compose.yml` in project root (from Part 3, File 4)
- [ ] `.gitignore` in project root (from Part 3, File 5)
- [ ] `PRD.md` in project root (the PRD document)
- [ ] `supabase/migrations/001_initial_schema.sql` (from Part 3, File 6)

### Environment
- [ ] `python -m venv venv && source venv/bin/activate` done
- [ ] `pip install -r requirements.txt` completed with no errors
- [ ] `docker-compose up -d` running (postgres + redis containers up)
- [ ] Database migration applied (`supabase db push` or local SQL)
- [ ] `.env` filled in and saved (never committed to git)

### Git
- [ ] `git init && git add . && git commit -m "chore: project setup"` done
- [ ] Pushed to GitHub (`git push -u origin main`)
- [ ] Confirmed `.env` is NOT in the push (check GitHub — it should not appear)

### Sanity Check
- [ ] `cd verifing && claude` opens Claude Code without error
- [ ] Claude Code can read `CLAUDE.md` (ask it: "What are the critical rules for this project?")

---

## PART 9 — HOW TO RUN A CLAUDE CODE SESSION

```bash
# 1. Enter project folder
cd verifing

# 2. Activate Python environment
source venv/bin/activate

# 3. Start Claude Code
claude

# 4. You'll see the Claude Code prompt:
# > 

# 5. Paste one prompt at a time from Part 6
# Wait for completion before pasting the next

# 6. After each prompt, run:
uvicorn api.main:app --reload     # Does it start without error?
pytest tests/ -v                  # Do tests pass?

# 7. If something breaks, tell Claude Code:
# "The server is throwing this error: [paste error]
# Fix it without changing the architecture defined in CLAUDE.md"

# 8. Commit after each working prompt:
git add .
git commit -m "feat: [describe what was just built]"
```

---

## PART 10 — EXPECTED TIMELINE

| Phase | What Gets Built | Time |
|-------|---------------|------|
| Pre-build setup (this doc) | Accounts, tools, files | 3–4 hours |
| Phase 0 (Prompts 1.1–1.10) | Skeleton API, DB, auth, rate limit, pre-processing | 1–2 days |
| Training data collection | 80+ NIN + passport images from Quick MFB | 1–2 weeks (while coding) |
| Phase 1 (Prompts 2.1–2.5) | ML models integrated, real extraction + fraud detection | 3–5 days |
| Quick MFB pilot | Accuracy validation, iteration | 2–4 weeks |
| Phase 2 (Prompt 3.1) | Compliance dashboard | 2–3 days |
| Go to market | 5 external customers | Weeks 11–16 |

---

*End of Pre-Build Starter Kit — VerifyNG*
