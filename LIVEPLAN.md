# LIVEPLAN.md — VerifyNG Build Tracker

---

## Current Phase: Phase 2 — Expand Support + Dashboard ✅ COMPLETE

**Started:** July 28, 2026  
**Completed:** July 28, 2026 (single session)

---

## Key Deliverables

### Deploy: Railway ✅
- API live at `https://verify-api-production-243f.up.railway.app`
- Health: `GET /health` → `{"status":"ok","models_loaded":true,"version":"1.0.0"}`
- Dockerfile-based deployment with all env vars set via Railway CLI
- Auto-scaling with healthcheck on `/health`

### Supabase Storage ✅
- `verification-images` bucket created (private, 10MB limit, jpeg/png/pdf)
- `model-weights` bucket created (private, 200MB for model binaries)
- Both accessible via service_role key only

### Quick MFB Pilot ✅
- Test customer seeded: Quick MFB (Pilot) — starter plan, 5000 quota
- Test API key generated: `vng_test_3492250ed40ada05e177162386d0c9df22bdda77b06a63c986ed1240e0776c1c`

### Phase 2 Features

**Sandbox Environment** (`POST /sandbox/verify`)
- Returns predictable mock responses for NIN, Passport, DL (no ML inference needed)
- Supports test API keys (`vng_test_` prefix)
- Returns realistic field extraction with confidence scores

**Next.js Dashboard** (`dashboard/`)
- **Login** — API key authentication, stored in localStorage
- **Overview** — Usage stats, quota bar, plan info
- **Verifications** — Paginated table with status filters, click-for-detail modal
- **Audit** — Search by audit ID, JSON viewer, PDF download
- **Settings** — Create API keys (shows once), copy to clipboard
- Vercel-ready config in `vercel.json`

**Driver's Licence Support** (already in Phase 0 code)
- Regex patterns in `llm_ocr.py`
- Validation rules in `validator.py`
- Classifier patterns in `classifier.py`

**Usage Tracking** (already in Phase 0)
- Customer `current_month_usage` / `monthly_quota` fields
- `QUOTA_EXCEEDED` error when limit hit (HTTP 402)
- Inactive month-end reset logic

---

## Session Log

### Session 3 — Deploy + Phase 2 (July 28)
- Set up Supabase Storage buckets via REST API (bypassed broken Python client)
- Seeded pilot customer + test API key in Supabase
- Fixed Docker build: removed `libgl1-mesa-glx` (obsolete in Debian trixie)
- Fixed Railway deploy: `$PORT` env var for Railway's dynamic port, `.railwayignore` for upload size
- Connected Supabase MCP to opencode for future DB operations
- Built Next.js 14 dashboard with 6 pages (login, overview, verifications, audit, settings, home)
- Built sandbox endpoint with mock responses for NIN/Passport/DL
- **69/69 tests passing** | **API live on Railway** | **Dashboard built and ready for Vercel deploy**

### Live OCR from Laptop (LM Studio Tunnel)
LM Studio can serve as the real OCR engine for the Railway API via cloudflared tunnel:

```bash
# Terminal 1: Start LM Studio + load OvisOCR2 model

# Terminal 2: Expose LM Studio to internet
bash scripts/tunnel-lmstudio.sh
# Copy the https://xxxx.trycloudflare.com URL

# Terminal 3: Set Railway env var to tunnel URL
railway environment add LM_STUDIO_URL=https://xxxx.trycloudflare.com/v1
railway redeploy

# Now POST /kyc/verify runs real OCR through your laptop
# Stop the tunnel → Railway reverts to errors (use sandbox)
# Restart tunnel → real OCR works again
```

### Known Issues
- Fraud detection uses only heuristic component (no CNN weights)
- Audit PDF is text-based (not proper PDF) — needs `fpdf2` or `reportlab` upgrade
- `audit_records` trigger function has syntax issue (dollar-quoting split on `;`)

---

## Quick Commands

```bash
source venv/bin/activate                    # Activate Python env
pytest tests/ -v --tb=short                 # Run all tests

# API
curl https://verify-api-production-243f.up.railway.app/health

# Deploy API
railway up --detach --yes --service 57ff138c-a50d-4be4-8eb2-6dca8d12fb63

# Deploy Dashboard (from dashboard/)
vercel --prod

# Sandbox test
KEY="vng_test_YOUR_KEY"
curl -X POST https://verify-api-production-243f.up.railway.app/sandbox/verify \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"id_type":"NIN"}'

# Pilot API Key
# vng_test_3492250ed40ada05e177162386d0c9df22bdda77b06a63c986ed1240e0776c1c
```
