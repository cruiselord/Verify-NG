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