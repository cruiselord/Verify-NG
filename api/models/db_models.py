from sqlalchemy import Column, String, Boolean, Integer, Float, DateTime, ForeignKey, JSON, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"

    id = Column(UUID, primary_key=True, server_default="gen_random_uuid()")
    company_name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(20))
    plan_id = Column(String(50), nullable=False, default="starter")
    monthly_quota = Column(Integer, nullable=False, default=1000)
    current_month_usage = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(UUID, primary_key=True, server_default="gen_random_uuid()")
    customer_id = Column(UUID, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    key_hash = Column(String(255), unique=True, nullable=False)
    key_prefix = Column(String(20), nullable=False)
    name = Column(String(100))
    environment = Column(String(10), nullable=False, default="live")
    is_active = Column(Boolean, nullable=False, default=True)
    last_used_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    revoked_at = Column(DateTime(timezone=True))


class Verification(Base):
    __tablename__ = "verifications"

    id = Column(String(30), primary_key=True)
    customer_id = Column(UUID, ForeignKey("customers.id"), nullable=False)
    api_key_id = Column(UUID, ForeignKey("api_keys.id"))
    reference_id = Column(String(255))
    document_type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)
    is_authentic = Column(Boolean)
    authentication_score = Column(Float)
    authentication_status = Column(String(20))
    extracted_fields = Column(JSON)
    validation_result = Column(JSON)
    fraud_signals = Column(JSON)
    fraud_check_result = Column(JSON)
    manual_review_flag = Column(Boolean, nullable=False, default=False)
    manual_review_reason = Column(String)
    manual_review_by = Column(UUID)
    manual_review_at = Column(DateTime(timezone=True))
    processing_time_ms = Column(Integer)
    image_storage_path = Column(String(500))
    model_version = Column(String(20))
    error_code = Column(String(50))
    error_message = Column(String)
    requesting_ip = Column(String(45))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class AuditRecord(Base):
    """THIS TABLE IS APPEND-ONLY. NEVER UPDATE OR DELETE."""
    __tablename__ = "audit_records"

    id = Column(String(30), primary_key=True)
    verification_id = Column(String(30), ForeignKey("verifications.id"))
    customer_id = Column(UUID, ForeignKey("customers.id"), nullable=False)
    customer_name = Column(String(255), nullable=False)
    document_type = Column(String(50), nullable=False)
    is_authentic = Column(Boolean)
    authentication_status = Column(String(20))
    extracted_fields_snapshot = Column(JSON)
    validation_snapshot = Column(JSON)
    requesting_ip = Column(String(45))
    api_key_prefix = Column(String(20))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class UsageEvent(Base):
    __tablename__ = "usage_events"

    id = Column(UUID, primary_key=True, server_default="gen_random_uuid()")
    customer_id = Column(UUID, ForeignKey("customers.id"), nullable=False)
    verification_id = Column(String(30))
    event_type = Column(String(50), nullable=False)
    billable = Column(Boolean, nullable=False, default=True)
    period_month = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
