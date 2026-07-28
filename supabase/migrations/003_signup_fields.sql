-- =============================================
-- VerifyNG Sign-up Wizard Fields
-- Migration: 003_signup_fields
-- =============================================

ALTER TABLE customers ADD COLUMN IF NOT EXISTS use_case VARCHAR(500);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS referral_source VARCHAR(255);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS company_size VARCHAR(50);
