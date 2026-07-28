from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import date, datetime


class ExtractedField(BaseModel):
    value: str
    confidence: float = Field(ge=0.0, le=1.0)


class ValidationCheck(BaseModel):
    passed: bool
    detail: Optional[str] = None


class ValidationResult(BaseModel):
    all_valid: bool
    checks: dict[str, ValidationCheck]
    warnings: list[str] = []


class FraudCheckResult(BaseModel):
    status: str
    score: float = Field(ge=0.0, le=1.0)
    signals_detected: list[str] = []
    manual_review_recommended: bool = False


class Metadata(BaseModel):
    reference_id: Optional[str] = None
    customer_name: Optional[str] = None


class KYCVerifyRequest(BaseModel):
    image_base64: str
    image_format: str = "jpeg"
    id_type: str = "AUTO"
    metadata: Optional[Metadata] = None


class KYCVerifyResponse(BaseModel):
    verification_id: str
    status: str
    timestamp: datetime
    document_type: str
    is_authentic: Optional[bool] = None
    authentication_score: Optional[float] = None
    authentication_status: Optional[str] = None
    fields: Optional[dict[str, ExtractedField]] = None
    validation: Optional[ValidationResult] = None
    fraud_check: Optional[FraudCheckResult] = None
    raw_content: Optional[str] = None
    metadata: Optional[dict] = None
    audit_record_id: Optional[str] = None


class ErrorDetail(BaseModel):
    code: str
    message: str
    http_status: int


class ErrorResponse(BaseModel):
    error: ErrorDetail


class UsageStats(BaseModel):
    plan: str
    monthly_quota: int
    used: int
    remaining: int
    reset_date: date


class APIKeyCreateResponse(BaseModel):
    key_id: str
    key_preview: str
    raw_key: str
    environment: str
    created_at: datetime


class VerificationListItem(BaseModel):
    id: str
    document_type: str
    status: str
    is_authentic: Optional[bool] = None
    created_at: datetime
    reference_id: Optional[str] = None
