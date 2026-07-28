# Product Requirements Document
# VerifyNG — Nigerian Identity OCR & KYC/KYB Verification Platform

**Version:** 1.0  
**Author:** Adegoke (Product Lead)  
**Status:** Draft — Ready for Engineering  
**Last Updated:** July 2026  
**Target IDE:** Claude Code

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Market Context](#3-market-context)
4. [Goals & Non-Goals](#4-goals--non-goals)
5. [User Personas](#5-user-personas)
6. [User Stories](#6-user-stories)
7. [Product Architecture](#7-product-architecture)
8. [Technical Architecture](#8-technical-architecture)
9. [ML Model Design](#9-ml-model-design)
10. [API Design](#10-api-design)
11. [Data Schema](#11-data-schema)
12. [Feature Requirements](#12-feature-requirements)
13. [Security & Compliance](#13-security--compliance)
14. [Competitive Moats](#14-competitive-moats)
15. [Pricing Model](#15-pricing-model)
16. [Success Metrics](#16-success-metrics)
17. [Build Phases & Roadmap](#17-build-phases--roadmap)
18. [Infrastructure & Deployment](#18-infrastructure--deployment)
19. [Open Questions](#19-open-questions)
20. [Acceptance Criteria](#20-acceptance-criteria)
21. [Appendix — Nigerian ID Reference](#21-appendix--nigerian-id-reference)

---

## 1. Executive Summary

**VerifyNG** is a B2B SaaS API platform that enables Nigerian financial institutions, fintechs, and businesses to perform instant, AI-powered identity verification for KYC (Know Your Customer) and KYB (Know Your Business) compliance workflows.

The platform accepts images of Nigerian identity documents, returns structured JSON with extracted fields, authenticates the document (real vs. forged), validates the data, and produces a compliance-ready audit trail — all in under 5 seconds.

**The core differentiator:** VerifyNG is purpose-built for Nigerian identity documents. It understands NIN, BVN, Driver's Licence, International Passport, CAC documents, and business registration certificates — with fraud detection logic trained on Nigerian-specific forgery patterns, not generic global models.

**Primary customer:** Tier-2 and Tier-3 Microfinance Banks, Payment Service Providers (PSPs), Payment Terminal Service Providers (PTSPs), digital lenders, and any business that must comply with CBN KYC directives and NDPA data handling requirements.

**Business model:** API subscription (monthly flat fee by tier) + per-verification overage. Target entry price: ₦150,000/month for up to 1,000 verifications.

**First customer:** Quick Microfinance Bank (internal pilot) — leveraging existing relationships to validate accuracy, compliance fit, and willingness to pay before external go-to-market.

---

## 2. Problem Statement

### 2.1 The Core Problem

Nigerian financial institutions are legally required (CBN KYC directives, AML/CFT regulations) to verify the identity of every customer they onboard. Today, this process is either:

- **Manual and error-prone:** Staff physically review documents, manually key in fields, and subjectively assess authenticity. Error rates of 15-30% are common in smaller MFBs.
- **Expensive and foreign-optimised:** Platforms like Sumsub, Smile Identity, and Onfido charge in USD, are optimised for global/Western ID formats, and provide weak accuracy on specifically Nigerian document types (especially NIN slips, old-style driver's licences, state-issued IDs).
- **Absent:** Many small MFBs, agent networks, and field-based lenders do no automated verification at all — exposing them to regulatory risk and fraud loss.

### 2.2 Who Suffers and How Often

| Who | Pain | Frequency |
|-----|------|-----------|
| Tier-2/3 MFB Compliance Teams | Manual review takes 20-40 min per customer; errors create CBN audit findings | Every customer onboarding |
| Fintech startups | Can't afford Sumsub's USD pricing ($0.50–$2.50/check); can't build in-house OCR | Every new user acquisition |
| Agent banking networks | Field agents collect docs manually, causing data loss, compliance gaps | Daily, per agent |
| Digital lenders / BNPL | Can't reliably verify borrower identity before disbursement | Every loan application |
| KYB compliance teams | Business registration verification is fully manual (CAC search + document check) | Every SME onboarding |

### 2.3 Cost of Not Solving This

- **Regulatory:** CBN audit findings for KYC deficiencies carry fines of ₦2M–₦50M per infraction; licence suspension risk for repeat failures.
- **Fraud:** Identity fraud at MFBs in Nigeria accounts for an estimated 30-40% of loan defaults in digital lending (NIBSS fraud reports 2024–2025).
- **Revenue loss:** Friction in KYC causes 40-60% drop-off in digital onboarding flows (industry average).
- **Competitive:** Any MFB or fintech that solves KYC speed becomes the acquirer of choice in their market segment.

---

## 3. Market Context

### 3.1 Target Market Size

- **Licensed MFBs in Nigeria:** ~900 (CBN data, 2025) — estimated 600 are tier-2/3 that lack automated KYC
- **Licensed PSPs/PSBs:** ~50 active, most reliant on manual or expensive vendor verification
- **Fintechs (unlicensed, using MFB/PSSP umbrella):** 200+ active startups in Nigeria
- **Total addressable market:** ~800 potential paying accounts
- **Serviceable obtainable market (Year 1):** 30–50 paying accounts
- **Revenue potential (Year 1):** ₦150k/month × 30 accounts = **₦54M ARR (~$34k USD)**

### 3.2 Competitive Landscape

| Competitor | Price | Nigerian ID Accuracy | Compliance Audit Trail | Local Support |
|------------|-------|---------------------|----------------------|---------------|
| Sumsub | ~$1–2.50/check (USD) | Medium (NIN: 75-80%) | Yes | No |
| Smile Identity | ~$0.50–1.50/check (USD) | Good (NIN: 85-90%) | Partial | Minimal |
| Onfido | ~$2–5/check (USD) | Poor on NIN/old licences | Yes | No |
| Prembly (Identitypass) | ₦50–150/check | Good | Partial | Yes |
| VerifyNG (us) | ₦75–200/check | Target: 95%+ | Yes + CBN-ready | Nigerian-built |

### 3.3 Why Now

- CBN's revised KYC directive (2023) tightened requirements for tiered KYC — increasing compliance urgency
- NDPA (2023) enforces data localisation — foreign vendors are increasingly problematic
- Rising digital onboarding adoption post-COVID has widened the KYC infrastructure gap
- AI/ML tooling (HuggingFace, open-source vision models) has matured enough to build this in-house profitably

---

## 4. Goals & Non-Goals

### 4.1 Goals

**G1 — Accuracy:** Achieve ≥92% field extraction accuracy across all supported Nigerian ID types within 90 days of launch. Reach ≥95% within 6 months via continuous fine-tuning.

**G2 — Fraud Detection:** Correctly classify real vs. forged documents with ≥88% precision and ≤10% false positive rate on real documents by v1.0.

**G3 — Speed:** Return a complete verification result (extracted fields + authentication + validation) in ≤5 seconds per document under normal load (≤100 concurrent requests).

**G4 — Compliance Readiness:** Every verification generates an immutable audit record containing: document type, extracted fields, authentication result, verification timestamp, and requesting entity — compatible with CBN KYC evidence requirements.

**G5 — Revenue:** Achieve ₦5M MRR within 12 months of public launch by acquiring 30+ paying institutional customers.

### 4.2 Non-Goals (v1.0)

**NG1 — Liveness Detection:** Biometric liveness checks (detecting if the person holding the ID is real, not a photo of a photo) will NOT be in v1.0. This requires separate hardware/camera capability and is a v2 feature.

**NG2 — Direct CBN Database Integration:** VerifyNG will NOT directly query NIMC, FRSC, or NIN databases in v1.0. This requires bilateral agreements and regulatory approval. Field extraction and fraud detection will be model-based only.

**NG3 — International IDs:** Non-Nigerian documents (Ghana card, UK DL, etc.) are explicitly out of scope for v1.0. The moat is Nigerian specificity.

**NG4 — Consumer-Facing Product:** VerifyNG is B2B API-only. No direct consumer-facing onboarding portal in v1.0. Customers build their own UI on top of the API.

**NG5 — SMS/WhatsApp Integration:** Verification workflows triggered via SMS or WhatsApp are v2 features. v1.0 is API only.

---

## 5. User Personas

### Persona 1: Compliance Officer (Primary Buyer)
- **Name:** Leticia A.
- **Role:** Head of Compliance, Tier-2 MFB
- **Pain:** Manually reviews KYC documents; dreads CBN audit season; worried about fraud slipping through
- **Goal:** Automate document checks, produce clean evidence for audits, reduce manual review time by 70%
- **Tech comfort:** Low — needs dashboard UI, not just API docs
- **Budget authority:** Yes, up to ₦300k/month without board approval
- **Decision criteria:** Accuracy, compliance coverage, local support, audit trail quality

### Persona 2: Developer / Engineering Lead (Primary Builder)
- **Name:** Philip O.
- **Role:** IT/Tech Lead at PSP or MFB
- **Pain:** Spends weeks integrating fragmented KYC vendors; documentation is poor; accuracy issues cause manual fallback
- **Goal:** Single REST API call that returns structured JSON; predictable error handling; sandbox to test in
- **Tech comfort:** High — reads API docs, tests in Postman, builds integration himself
- **Budget authority:** No — recommends to compliance/MD
- **Decision criteria:** API quality, response time, uptime, developer docs, error messages

### Persona 3: Fintech Founder (Expansion Buyer)
- **Name:** Taiwo K.
- **Role:** Founder/CTO, digital lending startup
- **Pain:** Sumsub is too expensive at early stage; building internal OCR is out of scope
- **Goal:** Drop-in KYC API that works in Nigeria, priced in naira, with decent accuracy
- **Tech comfort:** Very high
- **Budget authority:** Yes
- **Decision criteria:** Price, accuracy, time-to-integrate, trial availability

### Persona 4: MD / Executive Sponsor (Final Approver)
- **Name:** Mr. Dare A.
- **Role:** MD, Tier-2 MFB
- **Pain:** Liability from KYC failures; rising cost of compliance; customer onboarding friction
- **Goal:** Reduce compliance cost, reduce onboarding drop-off, demonstrate clean KYC to CBN
- **Tech comfort:** Low
- **Decision criteria:** Business case (ROI vs. current cost), vendor credibility, compliance coverage

---

## 6. User Stories

### 6.1 KYC Verification (Individual)

- **US-001:** As a compliance officer, I want to upload a scanned NIN document and receive extracted fields instantly so that I don't spend 20 minutes manually entering customer data.
- **US-002:** As a developer, I want to POST an image to an endpoint and receive a structured JSON response so that I can integrate verification into our onboarding flow in one afternoon.
- **US-003:** As a compliance officer, I want to know whether a submitted document has been flagged as potentially forged so that I can route it to manual review before approving a customer account.
- **US-004:** As a compliance officer, I want every verification to generate an audit record I can download as a PDF so that I can present evidence to CBN examiners.
- **US-005:** As a developer, I want a confidence score with every extracted field so that I can decide whether to auto-approve or route to human review.
- **US-006:** As a developer, I want the API to support both base64-encoded images and file uploads (multipart/form-data) so that I have flexibility in how I send documents.
- **US-007:** As a compliance officer, I want expired documents to be automatically flagged so that customers can't onboard with outdated IDs.
- **US-008:** As a developer, I want clear, machine-readable error codes so that my integration can handle edge cases (blurry image, wrong document type, partial document) without crashing.

### 6.2 KYB Verification (Business)

- **US-009:** As a compliance officer, I want to submit a CAC Certificate of Incorporation and receive extracted fields (company name, RC number, registration date, registered address, directors) so that I don't manually key in business customer data.
- **US-010:** As a compliance officer, I want to submit a CAC Form CO7 (particulars of directors) and have director names cross-referenced with NIN records so that I can confirm directors are who they claim to be.
- **US-011:** As a developer, I want a /kyb endpoint that accepts multiple documents in one request (certificate + form CO7 + utility bill) so that I can complete business onboarding in a single API call.

### 6.3 Dashboard & Audit

- **US-012:** As a compliance officer, I want a dashboard showing verification volume, pass rates, failure reasons, and fraud flags over time so that I can report to the MD on KYC quality.
- **US-013:** As an MD, I want to receive a weekly email summary of verification activity, flag rate, and cost vs. budget so that I have visibility without logging into the system.
- **US-014:** As a compliance officer, I want to manually override a fraud flag and record a reason so that edge cases (legitimate but damaged documents) don't block valid customers permanently.
- **US-015:** As a developer, I want to access verification history via the API (paginated, filterable by date and status) so that I can display history in our own UI without needing the VerifyNG dashboard.

### 6.4 Admin & Account Management

- **US-016:** As an account admin, I want to create and revoke API keys so that I can manage team access and rotate credentials without contacting support.
- **US-017:** As an account admin, I want to set a monthly verification budget and receive alerts when I hit 80% and 100% so that I don't incur unexpected overage charges.
- **US-018:** As a developer, I want a Sandbox environment with test document images and predictable responses so that I can integrate and test without consuming production credits.

---

## 7. Product Architecture

### 7.1 High-Level System Map

```
┌─────────────────────────────────────────────────────────────────┐
│                         CUSTOMER LAYER                          │
│  MFB Compliance UI  │  Fintech App  │  PSP Integration  │  API  │
└──────────────────────────────┬──────────────────────────────────┘
                               │ HTTPS REST
┌──────────────────────────────▼──────────────────────────────────┐
│                        API GATEWAY LAYER                        │
│   Auth (API Key + JWT)  │  Rate Limiting  │  Request Logging   │
└──────────────────────────────┬──────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│                      CORE SERVICE LAYER                         │
│                                                                 │
│  ┌─────────────────┐  ┌──────────────────┐  ┌──────────────┐  │
│  │  Document       │  │  ML Inference    │  │  Validation  │  │
│  │  Classifier     │  │  Engine          │  │  Engine      │  │
│  │  (what ID type) │  │  (field extract) │  │  (rules)     │  │
│  └────────┬────────┘  └────────┬─────────┘  └──────┬───────┘  │
│           │                   │                     │          │
│  ┌────────▼──────────────────▼─────────────────────▼───────┐  │
│  │               Fraud Detection Engine                     │  │
│  │  (image analysis + ML classification: real vs. fake)     │  │
│  └──────────────────────────┬────────────────────────────┘   │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼──────────────────────────────────┐
│                        DATA LAYER                              │
│   PostgreSQL (audit records)  │  S3/Supabase (doc images)     │
│   Redis (cache + rate limit)  │  Vector DB (future: fraud DB) │
└────────────────────────────────────────────────────────────────┘
```

### 7.2 Core Product Flows

**KYC Verification Flow:**
```
Customer submits image
       ↓
API Gateway authenticates request (API key)
       ↓
Document Classifier → "This is a NIN slip"
       ↓
Pre-processing (normalise orientation, enhance contrast, resize)
       ↓
ML Inference Engine → extract fields (name, NIN number, DOB, etc.)
       ↓
Fraud Detection Engine → real or forged? (confidence score)
       ↓
Validation Engine → is NIN format correct? Is the person 18+? Has the doc expired?
       ↓
Audit Record created (immutable log entry)
       ↓
JSON response returned to caller (<5 seconds)
```

---

## 8. Technical Architecture

### 8.1 Stack Selection

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| **API Framework** | FastAPI (Python) | Async support, fast, auto-generates OpenAPI docs, excellent ML library compatibility |
| **ML Runtime** | PyTorch + HuggingFace Transformers | Access to pre-trained document models; easy fine-tuning |
| **Primary Model** | Donut (naver-clova-ix/donut-base) | End-to-end document understanding; outputs JSON directly; runs on CPU |
| **Fraud Detection** | Custom CNN + OpenCV heuristics | Lightweight, fast, trainable on Nigerian ID patterns |
| **Image Processing** | OpenCV + Pillow | Pre-processing pipeline (deskew, denoise, contrast) |
| **Database** | PostgreSQL via Supabase | Audit records, customer accounts, API keys, verification history |
| **File Storage** | Supabase Storage (S3-compatible) | Encrypted document image storage with retention policies |
| **Cache / Rate Limit** | Redis (Upstash) | API rate limiting, response caching for duplicate submissions |
| **Auth** | API Key (HMAC) + JWT for dashboard | Simple B2B API key management |
| **Dashboard Frontend** | Next.js 14 + Tailwind | Compliance dashboard UI |
| **Deployment** | Railway (API) + Vercel (dashboard) | Low-ops, autoscaling, Nigerian latency acceptable |
| **Model Serving** | FastAPI + Uvicorn (model loaded in-memory) | Sub-second inference after model warmup |
| **Monitoring** | Sentry + custom logging | Error tracking, latency monitoring, accuracy tracking |
| **CI/CD** | GitHub Actions | Auto-deploy on push to main |

### 8.2 Repository Structure

```
verifing/
├── api/                          # FastAPI backend
│   ├── main.py                   # App entry point
│   ├── routers/
│   │   ├── kyc.py                # /kyc endpoints
│   │   ├── kyb.py                # /kyb endpoints
│   │   ├── audit.py              # /audit endpoints
│   │   └── admin.py              # /account, /keys endpoints
│   ├── services/
│   │   ├── classifier.py         # Document type classifier
│   │   ├── extractor.py          # ML field extraction service
│   │   ├── fraud_detector.py     # Fraud detection service
│   │   ├── validator.py          # Field validation rules
│   │   └── audit_writer.py       # Audit record creation
│   ├── models/
│   │   ├── schemas.py            # Pydantic request/response schemas
│   │   └── db_models.py          # SQLAlchemy ORM models
│   ├── ml/
│   │   ├── donut_model.py        # Donut model wrapper
│   │   ├── fraud_model.py        # Fraud CNN wrapper
│   │   ├── preprocessor.py       # Image pre-processing pipeline
│   │   └── weights/              # Model weights (gitignored, loaded from storage)
│   ├── middleware/
│   │   ├── auth.py               # API key validation
│   │   └── rate_limiter.py       # Redis-based rate limiting
│   └── utils/
│       ├── image_utils.py        # Image loading, format conversion
│       └── id_patterns.py        # Nigerian ID field patterns and regex
│
├── training/                     # ML training scripts (separate from API)
│   ├── datasets/
│   │   ├── prepare_dataset.py    # Data loading and splitting
│   │   └── augmentation.py       # Image augmentation for training
│   ├── finetune_donut.py         # Fine-tuning script for Donut
│   ├── train_fraud_detector.py   # Fraud CNN training script
│   └── evaluate_model.py         # Accuracy benchmarking
│
├── dashboard/                    # Next.js frontend
│   ├── app/
│   │   ├── (auth)/               # Login, signup pages
│   │   ├── dashboard/            # Main compliance dashboard
│   │   │   ├── overview/         # Volume, pass rates, cost
│   │   │   ├── verifications/    # Verification history table
│   │   │   └── audit/            # Audit record viewer + PDF export
│   │   └── settings/             # API keys, billing, alerts
│   └── components/
│       ├── VerificationCard/     # Single verification result UI
│       └── AuditExporter/        # PDF audit trail generator
│
├── docker/
│   ├── Dockerfile.api            # API container
│   └── docker-compose.yml        # Local dev environment
│
├── tests/
│   ├── test_extractor.py         # Unit tests for field extraction
│   ├── test_fraud_detector.py    # Unit tests for fraud detection
│   ├── test_validator.py         # Unit tests for validation rules
│   └── test_api.py               # API integration tests
│
├── .env.example
├── requirements.txt
├── README.md
└── PRD.md                        # This document
```

### 8.3 Environment Variables

```bash
# API
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
SUPABASE_URL=https://...
SUPABASE_SERVICE_KEY=...
SECRET_KEY=...                    # For JWT signing

# ML Models
MODEL_PATH=./api/ml/weights/
DONUT_MODEL_NAME=naver-clova-ix/donut-base
FRAUD_MODEL_PATH=./api/ml/weights/fraud_detector_v1.pth
INFERENCE_DEVICE=cpu              # or "cuda" if GPU available

# External Services (optional v1)
SENTRY_DSN=...

# Feature Flags
FRAUD_DETECTION_ENABLED=true
KYB_ENABLED=false                 # Enable in v1.1
SANDBOX_MODE=false
```

---

## 9. ML Model Design

### 9.1 The Three-Model Pipeline

VerifyNG uses three distinct models in sequence, each solving a specific sub-problem:

```
Image Input
    ↓
[Model 1] Document Type Classifier
    → Output: "NIN" | "BVN_CARD" | "DL" | "PASSPORT" | "CAC" | "UNKNOWN"
    ↓
[Model 2] Field Extractor (Donut, fine-tuned per document type)
    → Output: { name, id_number, dob, address, ... }
    ↓
[Model 3] Fraud Detector (CNN + OpenCV heuristics)
    → Output: { is_authentic: bool, confidence: float, fraud_signals: [] }
```

### 9.2 Model 1: Document Type Classifier

**Architecture:** MobileNetV3-Small (lightweight CNN)  
**Why:** Tiny model, runs in <50ms, only needs to classify 6-8 document types  
**Training data needed:** 50+ examples per class (minimum), ideally 200+  
**HuggingFace base:** `google/mobilenet_v3_small_1.0_224`  
**Output classes:**
- `NIN_SLIP` — National Identity Number slip (card or printed slip)
- `BVN_CARD` — BVN information card
- `DRIVERS_LICENCE` — Federal Road Safety Commission DL
- `INTERNATIONAL_PASSPORT` — Nigerian International Passport (data page)
- `VOTERS_CARD` — INEC Permanent Voter's Card
- `CAC_CERTIFICATE` — CAC Certificate of Incorporation
- `CAC_CO7` — CAC Form CO7 (directors)
- `UTILITY_BILL` — Utility bill (address verification)
- `UNKNOWN` — Cannot classify with sufficient confidence

**Acceptance threshold:** Only proceed to Model 2 if classifier confidence ≥ 0.80. Below this, return error code `DOC_TYPE_UNCLEAR`.

### 9.3 Model 2: Field Extractor

**Architecture:** Donut (Document Understanding Transformer)  
**Base model:** `naver-clova-ix/donut-base`  
**Why Donut:**
- End-to-end vision-language model — no need for separate OCR step
- Designed specifically for structured document understanding
- Fine-tunable on small datasets (50-200 examples is enough for a start)
- Outputs JSON directly from image without intermediate OCR text
- Runs on CPU (no GPU needed for inference)

**Fine-tuning approach:**  
One fine-tuned model variant per document type (or group similar types). This gives higher accuracy per ID type vs. one general model.

**Input:** RGB image (resized to 960×1280 for Donut standard input)  
**Output:** Token sequence decoded to JSON:
```json
{
  "surname": "OLADELE",
  "firstname": "ADEGOKE",
  "middle_name": "SAMUEL",
  "nin": "12345678901",
  "date_of_birth": "15-05-1990",
  "gender": "M",
  "address": "12 Adeleke Crescent, Surulere, Lagos",
  "issue_date": "10-03-2015",
  "expiry_date": "10-03-2025",
  "nationality": "NIGERIA"
}
```

**Training prompt format** (Donut task prompt):
```
<s_verifing><s_nin>{JSON ground truth}</s_nin></s_verifing>
```

**Training dataset structure:**
```
training/datasets/nin/
├── images/
│   ├── sample_001.jpg
│   ├── sample_002.jpg
│   └── ...
└── labels/
    ├── sample_001.json
    ├── sample_002.json
    └── ...
```

**Minimum viable training set:** 80 examples per document type (split 70/10 train/val).  
**Production target training set:** 500+ examples per type.

### 9.4 Model 3: Fraud Detector

**Architecture:** Two-stage — CNN classifier + OpenCV heuristics  
**Why two-stage:** CNN catches learned forgery patterns; heuristics catch common attacks (print-scan-print, digital edits, expired docs displayed as fresh)

**CNN Component:**

Base model: `microsoft/resnet-50` fine-tuned for binary classification (AUTHENTIC / FORGED)  
Output: `{ authentic_probability: float, forged_probability: float }`

Training data strategy (if labeled fakes not available):
1. Generate synthetic fakes: take real IDs, apply digital edits (text change, photo swap, date alteration) using Pillow
2. Apply print-scan degradation filters to simulate common low-effort fakes
3. Label all synthetic edits as FORGED, all real unmodified images as AUTHENTIC
4. Augment with brightness, contrast, rotation, compression artifacts

**OpenCV Heuristics Component** (rule-based, fast):

```python
fraud_heuristics = {
    "image_sharpness": check_laplacian_variance(image) < 80,      # Blurry = suspicious
    "color_consistency": check_color_histogram_anomaly(image),     # Colour bleed from editing
    "edge_coherence": check_edge_uniformity(image),                # Jagged edges from cut-paste
    "compression_artifact": check_jpeg_artifact_density(image),    # Over-compressed = re-saved
    "security_pattern": check_guilloche_pattern_present(image),    # Nigerian IDs have guilloche backgrounds
    "photo_boundary": check_photo_area_integrity(image),           # Photo swap detection
}
```

**Final fraud score:**  
`fraud_score = (cnn_forged_prob * 0.6) + (heuristics_positive_count / total_heuristics * 0.4)`

**Decision thresholds:**
- `fraud_score < 0.3` → AUTHENTIC (proceed)
- `0.3 ≤ fraud_score < 0.6` → SUSPICIOUS (flag for manual review, do not auto-reject)
- `fraud_score ≥ 0.6` → LIKELY_FORGED (reject, return warning)

### 9.5 Pre-processing Pipeline

All images go through this pipeline before any model inference:

```python
def preprocess(image_bytes: bytes) -> np.ndarray:
    # 1. Decode image
    image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    
    # 2. Check minimum resolution (reject if too small)
    if image.shape[0] < 300 or image.shape[1] < 300:
        raise ImageQualityError("Image too small — minimum 300x300px required")
    
    # 3. Correct orientation (EXIF data)
    image = correct_exif_orientation(image)
    
    # 4. Deskew (correct rotation up to ±15 degrees)
    image = auto_deskew(image)
    
    # 5. Denoise (mild Gaussian blur to reduce scan noise)
    image = cv2.GaussianBlur(image, (3, 3), 0)
    
    # 6. Enhance contrast (CLAHE — preserves local contrast)
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    lab[:, :, 0] = clahe.apply(lab[:, :, 0])
    image = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    
    # 7. Resize to model input dimensions
    image = cv2.resize(image, (960, 1280), interpolation=cv2.INTER_LANCZOS4)
    
    return image
```

### 9.6 Confidence Scoring

Every extracted field returns a per-field confidence score (0.0–1.0):

```json
{
  "fields": {
    "surname": { "value": "OLADELE", "confidence": 0.97 },
    "nin": { "value": "12345678901", "confidence": 0.91 },
    "date_of_birth": { "value": "15-05-1990", "confidence": 0.88 },
    "address": { "value": "12 Adeleke Crescent, Surulere", "confidence": 0.72 }
  }
}
```

Fields with confidence below 0.70 are flagged in the response as `LOW_CONFIDENCE` and trigger a recommendation for manual review.

---

## 10. API Design

### 10.1 Base URL

```
Production: https://api.verifing.co/v1
Sandbox:    https://sandbox.api.verifing.co/v1
```

### 10.2 Authentication

All requests require API key in header:
```
Authorization: Bearer vng_live_xxxxxxxxxxxxxxxxxxxxxxxx
```

Sandbox keys prefixed: `vng_test_`

### 10.3 Endpoints

---

#### POST `/kyc/verify`
Verify an individual identity document.

**Request (multipart/form-data):**
```
file: [binary image]        Required. JPEG, PNG, or PDF (first page only)
id_type: "AUTO" | "NIN" | "DL" | "PASSPORT" | "VOTERS_CARD"   Default: "AUTO"
metadata: { reference_id: "string" }    Optional. Your own reference ID
```

**Request (application/json — base64):**
```json
{
  "image_base64": "iVBORw0KGgo...",
  "image_format": "jpeg",
  "id_type": "AUTO",
  "metadata": {
    "reference_id": "CUST-00123",
    "customer_name": "Adegoke Oladele"
  }
}
```

**Response 200 OK:**
```json
{
  "verification_id": "ver_01J4X8Y9Z2ABC123DEF456",
  "status": "COMPLETED",
  "timestamp": "2026-07-28T10:34:22Z",
  "document_type": "NIN_SLIP",
  "is_authentic": true,
  "authentication_score": 0.91,
  "authentication_status": "AUTHENTIC",
  "fields": {
    "surname": { "value": "OLADELE", "confidence": 0.97 },
    "firstname": { "value": "ADEGOKE", "confidence": 0.96 },
    "middle_name": { "value": "SAMUEL", "confidence": 0.89 },
    "nin": { "value": "12345678901", "confidence": 0.99 },
    "date_of_birth": { "value": "1990-05-15", "confidence": 0.94 },
    "gender": { "value": "M", "confidence": 0.99 },
    "address": { "value": "12 Adeleke Crescent, Surulere, Lagos State", "confidence": 0.78 },
    "issue_date": { "value": "2015-03-10", "confidence": 0.91 },
    "expiry_date": { "value": "2025-03-10", "confidence": 0.93 }
  },
  "validation": {
    "all_valid": false,
    "checks": {
      "nin_format_valid": { "passed": true },
      "not_expired": { "passed": false, "detail": "Document expired on 2025-03-10" },
      "age_18_or_over": { "passed": true },
      "name_consistent": { "passed": true }
    },
    "warnings": ["DOCUMENT_EXPIRED"]
  },
  "fraud_check": {
    "status": "AUTHENTIC",
    "score": 0.09,
    "signals_detected": [],
    "manual_review_recommended": false
  },
  "metadata": {
    "reference_id": "CUST-00123",
    "processing_time_ms": 2340
  },
  "audit_record_id": "aud_01J4X8Y9Z2GHI789JKL012"
}
```

**Response 400 Bad Request:**
```json
{
  "error": {
    "code": "IMAGE_QUALITY_TOO_LOW",
    "message": "Image resolution is insufficient for accurate extraction. Minimum 300x300px required.",
    "http_status": 400
  }
}
```

**All Error Codes:**

| Code | HTTP | Meaning |
|------|------|---------|
| `AUTH_KEY_INVALID` | 401 | API key not found or revoked |
| `AUTH_KEY_EXPIRED` | 401 | API key expired |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests in time window |
| `QUOTA_EXCEEDED` | 402 | Monthly verification quota reached |
| `IMAGE_MISSING` | 400 | No image provided in request |
| `IMAGE_FORMAT_UNSUPPORTED` | 400 | File is not JPEG, PNG, or PDF |
| `IMAGE_TOO_LARGE` | 400 | Image exceeds 10MB limit |
| `IMAGE_QUALITY_TOO_LOW` | 400 | Resolution too low or image too blurry |
| `DOC_TYPE_UNCLEAR` | 422 | Cannot determine document type (confidence <0.80) |
| `DOC_TYPE_UNSUPPORTED` | 422 | Document type not supported in this plan |
| `EXTRACTION_FAILED` | 422 | Field extraction failed (model error) |
| `MULTIPLE_DOCS_DETECTED` | 422 | Image contains more than one document |
| `MODEL_UNAVAILABLE` | 503 | ML model temporarily unavailable |
| `INTERNAL_ERROR` | 500 | Unexpected server error |

---

#### POST `/kyb/verify`
Verify a Nigerian business entity (v1.1 — included in schema now for forward compatibility).

**Request:**
```json
{
  "documents": [
    {
      "type": "CAC_CERTIFICATE",
      "image_base64": "..."
    },
    {
      "type": "CAC_CO7",
      "image_base64": "..."
    }
  ],
  "metadata": {
    "reference_id": "BIZ-00456",
    "business_name": "Bestaf Payment Solutions Ltd"
  }
}
```

**Response 200 OK:**
```json
{
  "verification_id": "ver_01J4X8BIZEREF123",
  "status": "COMPLETED",
  "document_type": "CAC_BUNDLE",
  "is_authentic": true,
  "business_fields": {
    "company_name": { "value": "BESTAF PAYMENT SOLUTIONS LIMITED", "confidence": 0.95 },
    "rc_number": { "value": "RC1234567", "confidence": 0.98 },
    "registration_date": { "value": "2018-06-15", "confidence": 0.91 },
    "registered_address": { "value": "14 Bourdillon Road, Ikoyi, Lagos", "confidence": 0.83 },
    "company_type": { "value": "PRIVATE_COMPANY_LIMITED_BY_SHARES", "confidence": 0.99 }
  },
  "directors": [
    {
      "name": "OLADELE ADEGOKE SAMUEL",
      "nin_declared": "12345678901",
      "confidence": 0.89
    }
  ],
  "validation": {
    "rc_format_valid": { "passed": true },
    "not_dissolved": { "passed": true, "detail": "No dissolution record detected in document" },
    "address_consistent": { "passed": true }
  },
  "audit_record_id": "aud_01J4X8BIZBIZAUD456"
}
```

---

#### GET `/verifications/{verification_id}`
Retrieve a past verification record.

**Response:** Same schema as POST /kyc/verify response.

---

#### GET `/verifications`
List verifications with filtering.

**Query params:**
```
page=1
per_page=25
status=COMPLETED|FAILED|FLAGGED
date_from=2026-07-01
date_to=2026-07-31
document_type=NIN_SLIP
reference_id=CUST-00123
```

---

#### GET `/audit/{audit_record_id}`
Retrieve immutable audit record.

---

#### GET `/audit/{audit_record_id}/pdf`
Download compliance-ready PDF of audit record.

---

#### POST `/account/keys`
Create a new API key.

#### DELETE `/account/keys/{key_id}`
Revoke an API key.

#### GET `/account/usage`
Current month usage stats (verifications used, remaining, cost).

---

#### GET `/health`
```json
{ "status": "ok", "model_loaded": true, "version": "1.0.3" }
```

---

### 10.4 Webhooks (v1.1)

For async verification flows (for large file batches):

```
POST /webhooks
{
  "url": "https://yoursystem.com/verifing-webhook",
  "events": ["verification.completed", "verification.flagged"],
  "secret": "wh_secret_..."
}
```

---

## 11. Data Schema

### 11.1 PostgreSQL Tables

```sql
-- Customers (account holders)
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    plan_id VARCHAR(50) NOT NULL DEFAULT 'starter',    -- starter, growth, enterprise
    monthly_quota INTEGER NOT NULL DEFAULT 500,
    current_month_usage INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- API Keys
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) UNIQUE NOT NULL,    -- Store hash, not raw key
    key_prefix VARCHAR(20) NOT NULL,          -- First 8 chars for display (vng_live_xxx...)
    name VARCHAR(100),                         -- "Production Key", "Staging Key"
    environment VARCHAR(10) NOT NULL DEFAULT 'live',   -- live | test
    is_active BOOLEAN NOT NULL DEFAULT true,
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    revoked_at TIMESTAMPTZ
);

-- Verifications (main record)
CREATE TABLE verifications (
    id VARCHAR(30) PRIMARY KEY,              -- ver_01J4X8Y9Z2... (ULID-style)
    customer_id UUID REFERENCES customers(id),
    api_key_id UUID REFERENCES api_keys(id),
    reference_id VARCHAR(255),               -- Customer's own reference
    document_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,             -- COMPLETED | FAILED | FLAGGED
    is_authentic BOOLEAN,
    authentication_score DECIMAL(4,3),
    authentication_status VARCHAR(20),       -- AUTHENTIC | SUSPICIOUS | LIKELY_FORGED
    extracted_fields JSONB,                  -- Full field extraction result
    validation_result JSONB,                 -- Validation checks result
    fraud_signals JSONB,                     -- Fraud signals detected
    manual_review_flag BOOLEAN DEFAULT FALSE,
    manual_review_reason TEXT,
    manual_review_by UUID,
    manual_review_at TIMESTAMPTZ,
    processing_time_ms INTEGER,
    image_storage_path VARCHAR(500),         -- Encrypted path in Supabase Storage
    model_version VARCHAR(20),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Immutable Audit Records (NEVER UPDATE OR DELETE)
CREATE TABLE audit_records (
    id VARCHAR(30) PRIMARY KEY,              -- aud_01J4X8Y9Z2...
    verification_id VARCHAR(30) REFERENCES verifications(id),
    customer_id UUID REFERENCES customers(id),
    customer_name VARCHAR(255),
    document_type VARCHAR(50),
    is_authentic BOOLEAN,
    extracted_fields_snapshot JSONB,         -- Snapshot at time of verification
    validation_snapshot JSONB,
    requesting_ip VARCHAR(45),
    api_key_prefix VARCHAR(20),
    created_at TIMESTAMPTZ DEFAULT NOW()
    -- NOTE: No updated_at. This table is append-only. Never update rows.
);

-- Usage Ledger (billing)
CREATE TABLE usage_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id),
    verification_id VARCHAR(30),
    event_type VARCHAR(50),                  -- VERIFICATION_COMPLETED | VERIFICATION_FAILED
    billable BOOLEAN DEFAULT TRUE,
    period_month DATE,                       -- First day of the billing month
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes
CREATE INDEX idx_verifications_customer_id ON verifications(customer_id);
CREATE INDEX idx_verifications_created_at ON verifications(created_at);
CREATE INDEX idx_verifications_status ON verifications(status);
CREATE INDEX idx_verifications_reference_id ON verifications(reference_id);
CREATE INDEX idx_audit_records_customer_id ON audit_records(customer_id);
CREATE INDEX idx_usage_events_customer_period ON usage_events(customer_id, period_month);
```

### 11.2 Document Image Storage (Supabase Storage)

Bucket: `verification-images`  
Path pattern: `{customer_id}/{year}/{month}/{verification_id}.jpg`  
Access: Private (service-role key only, never public URLs)  
Encryption: AES-256 at rest (Supabase default)  
Retention: 90 days (NDPA compliance — delete after retention period)  
Deletion: Automated job runs nightly, removes images older than 90 days  

---

## 12. Feature Requirements

### 12.1 Must-Have — P0 (v1.0 Cannot Ship Without These)

**P0-001: NIN Slip Field Extraction**
- System must correctly extract all fields from a Nigerian NIN slip (printed or card format) with ≥90% accuracy.
- Acceptance: Given a clear NIN slip image (≥300dpi equivalent), when processed, then all 9 fields (surname, firstname, NIN number, DOB, gender, address, issue date, expiry date, tracking ID) are returned with individual confidence scores.

**P0-002: International Passport Data Page Extraction**
- Must extract: surname, given names, passport number, nationality, DOB, gender, place of birth, issue date, expiry date, MRZ lines.
- Acceptance: ≥90% field-level accuracy on clear image. MRZ must be parsed and cross-validated against data zone.

**P0-003: Driver's Licence Extraction**
- Must extract: surname, firstname, licence number, DOB, issue date, expiry date, licence class, state of issue.
- Acceptance: ≥88% accuracy (DLs vary significantly in format by state and year).

**P0-004: Fraud Detection — Authenticity Score**
- Every verification response must include `is_authentic` (boolean) and `authentication_score` (float 0-1).
- Acceptance: On a test set of 50 real + 50 synthetic fake IDs, fraud detector must achieve ≥85% recall on fakes and ≤15% false positive rate on real IDs.

**P0-005: Field Validation Rules**
- System must validate: NIN is 11 digits; passport number format (A00000000); DL number format; DOB is a valid date; expiry date is not in the past; age ≥ 18.
- Acceptance: All validation checks listed in validation.checks; failed checks listed in validation.warnings.

**P0-006: Audit Record Generation**
- Every completed verification (success or failure) must create an immutable audit record.
- Acceptance: Audit record exists in DB within 100ms of response returned. Record cannot be updated or deleted via API. Record contains: verification ID, customer ID, timestamp, document type, extracted fields, authentication result, requesting IP.

**P0-007: API Key Authentication**
- All endpoints require valid API key. Invalid keys return 401.
- Acceptance: Requests with no key, expired key, or revoked key return HTTP 401 with error code. Requests with valid key return 200 (if request is otherwise valid).

**P0-008: Rate Limiting**
- Starter plan: 10 requests/minute. Growth: 60/min. Enterprise: 300/min.
- Acceptance: Requests exceeding rate limit return HTTP 429 with `Retry-After` header.

**P0-009: Image Pre-Processing Pipeline**
- Pipeline must handle: JPEG, PNG, PDF (first page). Must auto-rotate based on EXIF. Must reject images below 300x300px with error `IMAGE_QUALITY_TOO_LOW`.
- Acceptance: Processing pipeline adds <500ms to total response time.

**P0-010: Sandbox Environment**
- Sandbox API (`vng_test_` keys) must accept test document images (provided in docs) and return predictable mock responses without consuming quota.
- Acceptance: All test images in docs return correct responses. Sandbox requests never bill customer.

### 12.2 Should-Have — P1 (High-priority fast follows)

**P1-001: Voters Card (PVC) Extraction** — INEC PVC format. Lower priority than NIN/Passport/DL.

**P1-002: Webhook Notifications** — POST to customer URL when verification completes. Required for async batch workflows.

**P1-003: Batch Verification Endpoint** — POST `/kyc/batch` — accept up to 10 images in one request. Returns array of verification results. Required for bulk onboarding.

**P1-004: Compliance Dashboard (Web UI)** — Next.js dashboard for compliance officers to: view verification history, filter by status/date, view fraud flags, generate monthly reports, export audit records as PDF.

**P1-005: Manual Review Override UI** — Dashboard feature where compliance officer can override a fraud flag (mark as authentic), record reason, and timestamp. Required for edge cases (legitimate but damaged documents).

**P1-006: Usage Alerts** — Email notification when customer hits 80% and 100% of monthly quota. Prevents unexpected service interruption.

**P1-007: Per-Field Confidence Threshold Config** — Let customers configure minimum confidence threshold via API settings. Below threshold, automatically flag for manual review instead of auto-approving.

**P1-008: MRZ Validation for Passports** — Parse Machine Readable Zone on passports. Cross-validate MRZ data against visual data zone. Flag discrepancy.

### 12.3 Future Considerations — P2 (Design to support but don't build now)

**P2-001: KYB / Business Verification** — CAC certificate + CO7 extraction + director NIN cross-reference. Requires separate model training and CAC document corpus.

**P2-002: Liveness Detection** — Biometric check that the person presenting the ID is live and matches the document photo. Requires camera integration, separate model.

**P2-003: NIMC / FRSC Database Integration** — Real-time NIN lookup and DL lookup against government databases. Requires bilateral agreements.

**P2-004: BVN Cross-Reference** — Validate extracted name against BVN database record. Requires CBN/NIBSS API agreement.

**P2-005: Facial Matching** — Compare selfie submitted by customer against passport photo extracted from ID. Requires a face recognition model pipeline.

**P2-006: WhatsApp Verification Flow** — Trigger KYC via WhatsApp (customer sends photo to number, gets result). Distribution channel for MFB agent banking.

**P2-007: Custom Fraud Rules Engine** — Let enterprise customers define custom fraud rules (e.g., "flag all documents from Kano issued before 2010") through a rules UI.

**P2-008: African Passport Support** — Extend to Ghana, Kenya, South Africa IDs for cross-border KYC (diaspora remittance use case).

---

## 13. Security & Compliance

### 13.1 Data Protection (NDPA 2023)

**Data Minimisation:**
- Only store images for 90 days (configurable down to 30 at customer request)
- Extracted fields stored indefinitely (audit requirement) but images deleted
- Never store BVN as standalone searchable field (CBN circular compliance)

**Data Localisation:**
- All data stored on servers in Nigeria or EU (Supabase defaults to EU-West if no Nigerian region available — document this in terms of service)
- No data transferred to US-based model inference endpoints

**Data Subject Rights:**
- Customers can request deletion of verification records (except audit records — those are immutable for 7 years per CBN requirement)
- Privacy Policy must clearly state retention periods

**Consent:**
- VerifyNG API customers are responsible for obtaining end-customer consent before submitting documents
- Include consent requirement in API Terms of Service

### 13.2 CBN KYC Compliance

**Supported Tiers:**

| CBN KYC Tier | Requirements | VerifyNG Support |
|-------------|-------------|-----------------|
| Tier 1 | Name + Phone only | Not applicable (no doc verification needed) |
| Tier 2 | NIN or BVN verification | ✅ NIN extraction + validation |
| Tier 3 | Face-to-face + document | ✅ Document verification (biometric via P2 roadmap) |

**Evidence Standard:**
Every audit record includes fields required for CBN KYC evidence:
- Customer identification date
- Document type and number
- Name as extracted from document
- Date of birth
- Verification method ("Automated OCR + Fraud Detection")
- Verification outcome
- Operator/system that conducted verification

### 13.3 Application Security

**API Security:**
- API keys stored as bcrypt hashes (never raw) — key shown to customer once on creation
- HTTPS enforced everywhere (HTTP requests return 301 redirect)
- Request body size limit: 10MB
- All inputs sanitised before processing

**Model Security:**
- Model weights stored in private storage — not committed to Git
- Inference sandbox: documents processed in isolated temp directory, cleaned after each request
- No document data logged in application logs (only verification ID + status)

**Infrastructure Security:**
- No direct database access from internet (Railway internal networking)
- Supabase Row Level Security on all tables
- Environment variables in Railway secrets (never in `.env` committed to Git)
- Automated dependency scanning in CI/CD (GitHub Dependabot)

### 13.4 Abuse Prevention

- **Duplicate detection:** Same image submitted twice within 60 seconds returns cached result (does not consume quota twice, but does charge the first time)
- **Document type mismatch abuse:** Log and alert if a customer submits >50% unrecognisable documents in a session (possible adversarial probing)
- **Rate limit bypass detection:** Alert if same IP hits limit from multiple API keys

---

## 14. Competitive Moats

### 14.1 Why VerifyNG Can Win (and Defend)

**Moat 1 — Nigerian ID Accuracy (Technical)**  
Every global competitor (Sumsub, Onfido, Smile) trains on global document corpuses where Nigeria is a minority. Their NIN accuracy is 75-85%. VerifyNG trains exclusively on Nigerian IDs. By Month 6, with 500+ training examples from Quick MFB and partner institutions, accuracy should reach 95%+. This accuracy gap is a selling point that is expensive for global vendors to close (they don't have the local data relationships).

**Moat 2 — Compliance Language (Regulatory)**  
VerifyNG audit records speak CBN KYC language. Field names, evidence formats, and report templates are designed to match exactly what a CBN examiner asks for during an audit. Global platforms produce generic compliance reports that compliance officers then need to translate. This is a meaningful friction reduction that gets deeper over time as CBN requirements change.

**Moat 3 — Data Localisation (Regulatory)**  
NDPA 2023 creates increasing friction for foreign vendors storing Nigerian identity data offshore. VerifyNG is domiciled in Nigeria, stores data locally, and can credibly commit to NDPA compliance. This becomes a harder moat as NDPA enforcement tightens.

**Moat 4 — Naira Pricing (Economic)**  
FX volatility makes USD-denominated SaaS a pain for Nigerian businesses. VerifyNG prices in naira with fixed monthly rates — no FX surprises. This alone eliminates a major objection for smaller institutions.

**Moat 5 — Training Data Flywheel (Compounding)**  
Every verification through VerifyNG is a potential training data point. As volume grows, the model improves. This flywheel is hard to replicate: a competitor can't easily access the same quality of Nigerian ID images. The first institution with the largest training set wins the accuracy race.

**Moat 6 — MRS Network Distribution (Go-to-Market)**  
Quick MFB and Bestaf's relationships with the MRS ecosystem — 5,000+ petrol stations, hundreds of agent banking touch points — provide a distribution channel that a well-funded startup couldn't easily buy. Winning the MRS ecosystem wins a reference customer with credibility in the market.

### 14.2 Risk: What Could Break These Moats

| Threat | Likelihood | Mitigation |
|--------|-----------|-----------|
| Smile Identity improves NIN accuracy to 95% | Medium | Differentiate on compliance language + naira pricing + local support |
| NIMC launches free NIN verification API (direct lookup) | Medium | Pivot to orchestration layer — integrate NIMC + add fraud detection layer on top |
| Large bank builds in-house | Low | Banks don't build SaaS; they buy SaaS |
| Prembly (Identitypass) adds fraud detection | High | Stay ahead on accuracy; deepen compliance features |

---

## 15. Pricing Model

### 15.1 Subscription Tiers

| Plan | Monthly Fee | Included Verifications | Overage Rate | Support |
|------|------------|----------------------|-------------|---------|
| **Starter** | ₦150,000 | 1,000 | ₦200/extra | Email only |
| **Growth** | ₦350,000 | 3,500 | ₦150/extra | Email + Slack |
| **Scale** | ₦700,000 | 10,000 | ₦100/extra | Dedicated CSM |
| **Enterprise** | Custom (₦1M+) | Custom | Custom | SLA + onsite support |

### 15.2 Pricing Rationale

- Sumsub equivalent: ~$1.50/check = ₦2,400 per check (current rate)
- VerifyNG Starter: ₦150k/month ÷ 1,000 checks = ₦150/check
- **Price is 16× cheaper than Sumsub equivalent for a mid-volume customer**
- For a tier-2 MFB onboarding 500 customers/month, annual saving vs. Sumsub = ₦(2,400–150) × 500 × 12 = **₦13.5M/year**
- This ROI argument closes the deal with the MD persona

### 15.3 Add-On Revenue (v1.1+)

- **KYB Module:** Additional ₦100,000/month (business document verification)
- **API Audit Pack:** ₦50,000/month (advanced audit PDF templates, CBN submission-ready format)
- **Priority SLA:** ₦75,000/month (99.9% uptime SLA with financial penalty)

### 15.4 Pilot Pricing (Quick MFB)

Offer Quick MFB a 90-day pilot at zero cost in exchange for:
1. Access to 200+ historical NIN/document images for training (anonymised, with consent)
2. Commitment to provide accuracy feedback on 50 random verifications per week
3. Reference customer status (can name them in sales conversations)
4. First paid contract at Starter tier after pilot

---

## 16. Success Metrics

### 16.1 Leading Indicators (Measure Weekly)

| Metric | Target (Month 1) | Target (Month 3) |
|--------|-----------------|-----------------|
| API response time (p95) | <5 seconds | <3 seconds |
| NIN extraction accuracy | ≥88% | ≥93% |
| Passport extraction accuracy | ≥90% | ≥94% |
| Fraud detection precision | ≥85% | ≥90% |
| False positive rate (real IDs flagged) | <15% | <10% |
| Sandbox onboarding completion rate | >70% | >80% |
| API integration time (avg customer) | <1 day | <4 hours |

### 16.2 Lagging Indicators (Measure Monthly)

| Metric | Target (Month 3) | Target (Month 12) |
|--------|-----------------|------------------|
| Paying customers | 3 | 30 |
| MRR | ₦450,000 | ₦5,000,000 |
| Monthly verifications processed | 3,000 | 60,000 |
| Customer churn rate | <5% | <3% |
| Net Promoter Score | >30 | >50 |
| % customers on annual contract | 0% | 30% |

### 16.3 Model Quality Metrics (Track Every Model Update)

- Field-level F1 score per document type (NIN, DL, Passport)
- Fraud detection AUC-ROC
- False positive rate (real ID rejected as forged)
- False negative rate (fake ID accepted as real)
- Confidence calibration (does confidence 0.9 actually mean 90% accuracy?)

---

## 17. Build Phases & Roadmap

### Phase 0 — Foundation (Week 1–2)

**Goal:** Local development environment, skeleton API, model pipeline working on a test image.

Tasks:
- [ ] Set up repository structure (as defined in §8.2)
- [ ] Set up FastAPI skeleton with `/health` and `/kyc/verify` endpoint stubs
- [ ] Set up PostgreSQL schema on Supabase (tables from §11.1)
- [ ] Set up Supabase Storage bucket for document images
- [ ] Configure Railway project (API container)
- [ ] Load Donut base model locally, confirm it runs on test image
- [ ] Load MobileNetV3 base model for document classifier
- [ ] Load ResNet-50 base model for fraud detector
- [ ] Write pre-processing pipeline (`preprocessor.py`)
- [ ] Write image utility functions (`image_utils.py`)
- [ ] Set up GitHub Actions CI pipeline (lint + test on push)

**Deliverable:** Running API on localhost that accepts an image and returns a stub response with model loaded.

---

### Phase 1 — MVP KYC (Week 3–6)

**Goal:** End-to-end KYC verification for NIN slips and International Passports, deployed and tested with Quick MFB pilot images.

Tasks:
- [ ] Fine-tune document type classifier on available NIN + Passport samples
- [ ] Fine-tune Donut model on NIN field extraction (minimum 80 samples)
- [ ] Fine-tune Donut model on Passport field extraction (minimum 80 samples)
- [ ] Build fraud detection heuristics (OpenCV component)
- [ ] Write field validation rules for NIN + Passport (`validator.py`)
- [ ] Implement full API pipeline: classify → preprocess → extract → fraud check → validate → audit → respond
- [ ] Implement API key authentication middleware
- [ ] Implement rate limiting (Redis)
- [ ] Write audit record creation (`audit_writer.py`)
- [ ] Deploy API to Railway
- [ ] Set up Postman collection with example requests
- [ ] Internal test with 50 NIN samples from Quick MFB pilot

**Deliverable:** Live API at `api.verifing.co/v1` that works on NIN and Passport documents. Quick MFB pilot begins.

---

### Phase 2 — Expand Document Support + Improve Accuracy (Week 7–10)

**Goal:** Add Driver's Licence support, improve accuracy based on Quick MFB pilot feedback, add basic dashboard.

Tasks:
- [ ] Fine-tune Donut model on Driver's Licence (80+ samples)
- [ ] Add DL field validation rules
- [ ] Retrain document classifier to include DL class
- [ ] Review Quick MFB pilot accuracy data — retrain on misclassified examples
- [ ] Train fraud detection CNN on synthetic fake dataset
- [ ] Build Next.js dashboard: login, verification history table, basic stats
- [ ] Build audit record PDF export
- [ ] Add Sandbox environment (separate database, mock model responses)
- [ ] Write API documentation (OpenAPI auto-generated + Postman collection + README)
- [ ] Add usage tracking + monthly quota enforcement

**Deliverable:** NIN + Passport + DL supported at ≥90% accuracy. Dashboard live. Sandbox live. Ready for external beta customers.

---

### Phase 3 — Go to Market (Week 11–16)

**Goal:** Acquire 5 paying customers outside Quick MFB. Prove revenue model.

Tasks:
- [ ] Set up billing (Paystack integration for subscription payments)
- [ ] Self-serve signup flow (email verification → sandbox API key → upgrade to live)
- [ ] Add Voters Card (PVC) support
- [ ] Add webhook support
- [ ] Add batch verification endpoint
- [ ] Build manual review override UI in dashboard
- [ ] Add usage alerts (email at 80% + 100% quota)
- [ ] Set up Sentry for error monitoring
- [ ] Cold outreach to 20 tier-2 MFBs and 10 fintech startups
- [ ] LinkedIn content strategy: publish accuracy benchmark vs. Sumsub + Smile Identity

**Deliverable:** 5 paying external customers, ₦750k MRR, model accuracy ≥92% on NIN.

---

### Phase 4 — Scale & Moat Deepening (Month 4–12)

- KYB module (CAC certificate + CO7 extraction)
- BVN cross-reference integration (NIBSS agreement)
- Facial matching (selfie vs. ID photo)
- MRZ deep validation for passports
- Custom compliance report templates
- NDPA audit readiness pack
- Enterprise SLA tier
- Target: 30 paying customers, ₦5M MRR

---

## 18. Infrastructure & Deployment

### 18.1 Production Architecture

```
Client → Cloudflare (DDoS, TLS) → Railway (FastAPI API) → Supabase (DB + Storage)
                                                         → Upstash Redis (rate limit)
                                                         → Sentry (error tracking)

Dashboard → Vercel (Next.js) → Railway API → Supabase
```

### 18.2 Railway Configuration

**Service:** `verifing-api`  
**Runtime:** Python 3.11 Docker container  
**Start command:** `uvicorn api.main:app --host 0.0.0.0 --port $PORT --workers 2`  
**Min replicas:** 1 (scale to 3 under load)  
**Health check:** `GET /health` — must return 200 within 10 seconds  
**Memory:** 2GB minimum (Donut model + ResNet-50 = ~1.2GB loaded in-memory)  
**CPU:** 2 vCPU minimum for acceptable inference latency  

**Model Loading Strategy:**  
Models are loaded once at startup (not per-request) to avoid cold start latency.

```python
# api/main.py
from contextlib import asynccontextmanager
from .ml.donut_model import DonutExtractor
from .ml.fraud_model import FraudDetector

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load models on startup
    app.state.donut = DonutExtractor(model_path=settings.DONUT_MODEL_PATH)
    app.state.fraud_detector = FraudDetector(model_path=settings.FRAUD_MODEL_PATH)
    print("Models loaded. Ready.")
    yield
    # Cleanup on shutdown
    del app.state.donut
    del app.state.fraud_detector

app = FastAPI(lifespan=lifespan)
```

### 18.3 Model Weights Storage & Loading

Model weights are NOT in the Git repository (too large). They are stored in Supabase Storage (private bucket: `model-weights`) and downloaded to the container on startup.

```python
# Startup model download
def download_model_weights():
    supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)
    weights = supabase.storage.from_("model-weights").download("donut_nin_v1.pth")
    with open("./api/ml/weights/donut_nin_v1.pth", "wb") as f:
        f.write(weights)
```

### 18.4 Monitoring

**Sentry:** Capture all unhandled exceptions. Include verification ID in Sentry context.

**Custom Metrics (log to PostgreSQL):**
- Verification latency per document type
- Model accuracy (when ground truth available from manual review)
- Fraud flag rate per customer (to detect adversarial behaviour)
- Error rate per error code (to find systematic issues)

**Uptime:** Target 99.5% uptime (Railway managed hosting).

### 18.5 Local Development

```bash
# Clone and setup
git clone https://github.com/cruiselord/verifing.git
cd verifing

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Fill in .env values

# Start database (if running locally)
docker-compose up -d postgres redis

# Start API
uvicorn api.main:app --reload --port 8000

# API available at http://localhost:8000
# Docs at http://localhost:8000/docs (Swagger UI auto-generated)
```

---

## 19. Open Questions

| # | Question | Owner | Blocking? | Status |
|---|----------|-------|-----------|--------|
| OQ-01 | Can Quick MFB legally provide historical NIN images for training? Who approves this — Leticia or the MD? What's the consent mechanism? | Adegoke → Leticia | **YES — blocks Phase 1 fine-tuning** | Open |
| OQ-02 | What accuracy % does Quick MFB's compliance team consider "good enough" to replace manual review? 90%? 95%? | Adegoke → Leticia | Yes — sets target for pilot success | Open |
| OQ-03 | Does NDPA permit storing extracted identity fields (NIN number, name, DOB) indefinitely for audit purposes, or must these also be deleted after 90 days? | Adegoke → Legal | Yes — affects data schema | Open |
| OQ-04 | Will Quick MFB sign a reference customer agreement after the 90-day pilot? | Adegoke → Mr. Dare | No — but affects GTM timing | Open |
| OQ-05 | Can we use Google Vision API or AWS Textract as a fallback OCR if Donut confidence is <0.70, without violating NDPA data localisation? | Engineering | No — affects architecture decision | Open |
| OQ-06 | What is the NIMC API application process and timeline? Should we apply now even though direct lookup is a v2 feature? | Adegoke | No | Open |
| OQ-07 | Is GPU inference needed for target response time of <5 seconds, or can CPU handle it at acceptable load? | Engineering (Philip) | No — can start with CPU, test at load | Open |
| OQ-08 | What's the minimum viable training dataset? Can we generate synthetic fake IDs for fraud detection training using open-source tools without legal issues? | Engineering | No — but affects Phase 1 timeline | Open |

---

## 20. Acceptance Criteria

### 20.1 Phase 1 Go/No-Go Criteria

The API does NOT go to external customers until ALL of these pass:

- [ ] NIN field extraction accuracy ≥88% on a holdout test set of 50 images (not in training set)
- [ ] International Passport extraction accuracy ≥88% on holdout test set of 30 images
- [ ] Fraud detector false positive rate (real IDs flagged as fake) ≤15% on holdout test set
- [ ] API response time p95 ≤5 seconds on a single Railway instance (under 10 concurrent requests)
- [ ] All P0 requirements tested and passing (see §12.1)
- [ ] Audit record created for 100% of verification requests (confirmed by DB query)
- [ ] Sandbox environment returns correct mock responses for all test images in documentation
- [ ] API key authentication correctly blocks unauthenticated requests (tested with automated tests)
- [ ] Rate limiting correctly returns 429 when limit exceeded (tested)
- [ ] Zero raw document images stored in application logs

### 20.2 Model Accuracy Acceptance Tests

**NIN Extraction Test Set:**
- Given 50 clear NIN slip images from Quick MFB pilot
- When each is submitted to `/kyc/verify?id_type=NIN`
- Then:
  - ≥45/50 return correct `nin` field value (90%)
  - ≥44/50 return correct `surname` field value (88%)
  - ≥44/50 return correct `date_of_birth` field value (88%)
  - Average confidence score for correct extractions ≥0.85
  - All 50 return a result within 5 seconds

**Fraud Detection Test Set:**
- Given 50 real NIN slips + 50 synthetic fakes
- When each is submitted
- Then:
  - ≥42/50 real IDs classified as AUTHENTIC (≤16% false positive rate)
  - ≥42/50 fake IDs classified as SUSPICIOUS or LIKELY_FORGED (≥84% recall)

---

## 21. Appendix — Nigerian ID Reference

### 21.1 Supported Document Types

**NIN Slip (National Identity Number)**
- Issuing authority: National Identity Management Commission (NIMC)
- Formats: Old printed slip, new NIMC card (plastic), NIMC Mobile ID
- Key fields: NIN (11 digits), surname, firstname, middle name, DOB, gender, address, tracking ID, issue date
- Common fraud types: Bleached and reprinted slips, digitally altered NIN numbers, photo swaps

**International Passport**
- Issuing authority: Nigeria Immigration Service (NIS)
- Key fields: Surname, given names, passport number (A-XXXXXXXX format), nationality, DOB, gender, place of birth, issue date, expiry date (5 or 10 years), MRZ lines
- MRZ: 2 lines × 44 characters (ICAO standard)
- Common fraud types: Altered expiry date, photo substitution, counterfeit booklets

**Driver's Licence**
- Issuing authority: Federal Road Safety Commission (FRSC)
- Key fields: Licence number, surname, firstname, DOB, issue date, expiry date, licence class (A, B, C, D, E), state of issue, blood group
- Important: Licence format varied significantly before 2019 digital cards. Pre-2019 licences have lower extraction accuracy.
- Common fraud types: Altered expiry date, class modification

**Permanent Voter's Card (PVC)**
- Issuing authority: Independent National Electoral Commission (INEC)
- Key fields: VIN (Voter Identification Number), surname, firstname, DOB, LGA, ward, state, polling unit, gender
- Common issue: PVC quality varies significantly by printing batch

**BVN Information Card**
- Issuing authority: Bank-issued (BVN enrolled via CBN/banks)
- Key fields: BVN (11 digits), account name, bank name
- Note: BVN itself cannot be verified by VerifyNG without NIBSS agreement (v2 feature)

### 21.2 NIN Field Format Reference

```
NIN:              11 digits, all numeric, e.g. 12345678901
Surname:          Uppercase, max 50 chars
Firstname:        Uppercase, max 50 chars
Middle Name:      Uppercase, max 50 chars (may be blank)
Date of Birth:    DD-MM-YYYY on document, normalise to YYYY-MM-DD in JSON
Gender:           "M" or "F"
Address:          Free text, max 200 chars
Tracking ID:      Alphanumeric, varies in format by issue batch
Issue Date:       DD-MM-YYYY on document
Expiry Date:      DD-MM-YYYY (usually 10 years from issue)
```

### 21.3 Validation Rules by Document Type

```python
VALIDATION_RULES = {
    "NIN_SLIP": {
        "nin": lambda v: len(v) == 11 and v.isdigit(),
        "date_of_birth": lambda v: is_valid_date(v) and age_from_dob(v) >= 18,
        "expiry_date": lambda v: is_valid_date(v) and not is_expired(v),
        "gender": lambda v: v in ["M", "F", "MALE", "FEMALE"],
    },
    "INTERNATIONAL_PASSPORT": {
        "passport_number": lambda v: bool(re.match(r'^[A-Z][0-9]{8}$', v)),
        "date_of_birth": lambda v: is_valid_date(v) and age_from_dob(v) >= 18,
        "expiry_date": lambda v: is_valid_date(v) and not is_expired(v),
        "mrz_check": lambda v: validate_mrz_checksum(v),
    },
    "DRIVERS_LICENCE": {
        "licence_number": lambda v: bool(re.match(r'^[A-Z]{3}-[0-9]{5}[A-Z]{2}$', v)),
        "date_of_birth": lambda v: is_valid_date(v) and age_from_dob(v) >= 18,
        "expiry_date": lambda v: is_valid_date(v) and not is_expired(v),
    }
}
```

---

*End of PRD — Version 1.0*

*Next step: Run this document through Claude Code with the instruction: "Build the Phase 0 and Phase 1 implementation of VerifyNG as described in this PRD." Start with `api/main.py`, the database schema, and the pre-processing pipeline.*
