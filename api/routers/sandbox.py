import logging
import time
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request

from api.config import settings
from api.middleware.auth import get_auth_context
from api.models.schemas import (
    KYCVerifyResponse, ExtractedField, ValidationResult, ValidationCheck, FraudCheckResult,
)
from api.utils.id_generator import generate_verification_id

logger = logging.getLogger(__name__)
router = APIRouter()


MOCK_RESPONSES = {
    "NIN": {
        "document_type": "NIN_SLIP",
        "is_authentic": True,
        "authentication_score": 0.94,
        "authentication_status": "AUTHENTIC",
        "fields": {
            "surname": ExtractedField(value="OLADELE", confidence=0.97),
            "firstname": ExtractedField(value="ADEGOKE", confidence=0.96),
            "middle_name": ExtractedField(value="SAMUEL", confidence=0.89),
            "nin": ExtractedField(value="12345678901", confidence=0.99),
            "date_of_birth": ExtractedField(value="1990-05-15", confidence=0.94),
            "gender": ExtractedField(value="M", confidence=0.99),
            "address": ExtractedField(value="12 Test Street, Surulere, Lagos", confidence=0.78),
            "issue_date": ExtractedField(value="2015-03-10", confidence=0.91),
            "expiry_date": ExtractedField(value="2025-03-10", confidence=0.93),
        },
    },
    "PASSPORT": {
        "document_type": "INTERNATIONAL_PASSPORT",
        "is_authentic": True,
        "authentication_score": 0.96,
        "authentication_status": "AUTHENTIC",
        "fields": {
            "surname": ExtractedField(value="OLADELE", confidence=0.98),
            "given_names": ExtractedField(value="ADEGOKE SAMUEL", confidence=0.97),
            "passport_number": ExtractedField(value="A12345678", confidence=0.99),
            "nationality": ExtractedField(value="NIGERIAN", confidence=0.99),
            "date_of_birth": ExtractedField(value="1990-05-15", confidence=0.95),
            "gender": ExtractedField(value="M", confidence=0.99),
            "place_of_birth": ExtractedField(value="LAGOS", confidence=0.85),
            "issue_date": ExtractedField(value="2020-01-15", confidence=0.92),
            "expiry_date": ExtractedField(value="2030-01-14", confidence=0.94),
        },
    },
    "DL": {
        "document_type": "DRIVERS_LICENCE",
        "is_authentic": True,
        "authentication_score": 0.91,
        "authentication_status": "AUTHENTIC",
        "fields": {
            "surname": ExtractedField(value="OLADELE", confidence=0.96),
            "firstname": ExtractedField(value="ADEGOKE", confidence=0.95),
            "licence_number": ExtractedField(value="ABC-12345DE", confidence=0.98),
            "date_of_birth": ExtractedField(value="1990-05-15", confidence=0.93),
            "issue_date": ExtractedField(value="2022-03-10", confidence=0.90),
            "expiry_date": ExtractedField(value="2027-03-09", confidence=0.92),
            "licence_class": ExtractedField(value="B", confidence=0.99),
            "state_of_issue": ExtractedField(value="LAGOS", confidence=0.88),
        },
    },
    "PVC": {
        "document_type": "VOTERS_CARD",
        "is_authentic": True,
        "authentication_score": 0.93,
        "authentication_status": "AUTHENTIC",
        "fields": {
            "surname": ExtractedField(value="OLADELE", confidence=0.97),
            "firstname": ExtractedField(value="ADEGOKE", confidence=0.96),
            "vin": ExtractedField(value="90A1B2C3D4E5F6G7H8I", confidence=0.99),
            "date_of_birth": ExtractedField(value="1990-05-15", confidence=0.94),
            "gender": ExtractedField(value="M", confidence=0.99),
        },
    },
    "BVN": {
        "document_type": "BVN_CARD",
        "is_authentic": True,
        "authentication_score": 0.92,
        "authentication_status": "AUTHENTIC",
        "fields": {
            "account_name": ExtractedField(value="OLADELE ADEGOKE SAMUEL", confidence=0.96),
            "bvn": ExtractedField(value="1234567890", confidence=0.99),
            "bank_name": ExtractedField(value="ACCESS BANK", confidence=0.88),
        },
    },
    "FLAGGED": {
        "document_type": "NIN_SLIP",
        "is_authentic": False,
        "authentication_score": 0.65,
        "authentication_status": "SUSPICIOUS",
        "fields": {
            "surname": ExtractedField(value="OLADELE", confidence=0.72),
            "firstname": ExtractedField(value="ADEGOKE", confidence=0.68),
            "nin": ExtractedField(value="12345678901", confidence=0.75),
            "date_of_birth": ExtractedField(value="1990-05-15", confidence=0.71),
            "gender": ExtractedField(value="M", confidence=0.80),
        },
    },
}


def _make_mock_response(doc_type: str, customer_id: Optional[str] = None) -> KYCVerifyResponse:
    mock = MOCK_RESPONSES.get(doc_type, MOCK_RESPONSES["NIN"])
    verification_id = generate_verification_id()

    validation = ValidationResult(
        all_valid=True,
        checks={
            "nin_format_valid": ValidationCheck(passed=True),
            "not_expired": ValidationCheck(passed=True),
        },
        warnings=[],
    )

    fraud = FraudCheckResult(
        status="AUTHENTIC",
        score=mock["authentication_score"],
        signals_detected=[],
        manual_review_recommended=False,
    )

    return KYCVerifyResponse(
        verification_id=verification_id,
        status="COMPLETED",
        timestamp=datetime.utcnow(),
        document_type=mock["document_type"],
        is_authentic=mock["is_authentic"],
        authentication_score=mock["authentication_score"],
        authentication_status=mock["authentication_status"],
        fields=mock["fields"],
        validation=validation,
        fraud_check=fraud,
        raw_content=f"FEDERAL REPUBLIC OF NIGERIA (sandbox mock)\n{mock['document_type']}\n" + "\n".join(f"{k}: {v.get('value','')}" for k, v in mock["fields"].items()),
        metadata={
            "reference_id": None,
            "processing_time_ms": 120,
            "sandbox": True,
        },
        audit_record_id=f"aud_{verification_id[4:]}",
    )


@router.post("/verify", response_model=KYCVerifyResponse)
async def sandbox_verify(
    request: Request,
    body: dict,
    x_forwarded_for: Optional[str] = Header(None),
    auth: dict = Depends(get_auth_context),
):
    id_type = body.get("id_type", "AUTO")

    doc_type_map = {
        "NIN": "NIN", "PASSPORT": "PASSPORT", "DL": "DL",
        "DRIVERS_LICENCE": "DL", "PVC": "PVC", "VOTERS_CARD": "PVC",
        "BVN": "BVN", "BVN_CARD": "BVN",
        "FLAGGED": "FLAGGED",
    }
    mapped = doc_type_map.get(id_type, "NIN")

    return _make_mock_response(mapped, auth.get("customer_id"))
