import logging
import time
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request

from api.config import settings
from api.middleware.auth import get_api_key, hash_api_key, get_auth_context
from api.middleware.rate_limiter import check_rate_limit
from api.ml.preprocessor import preprocess, ImageQualityError
from api.models.database import get_supabase
from api.models.schemas import KYCVerifyRequest, KYCVerifyResponse
from api.services.audit_writer import create_audit_record
from api.services.classifier import resolve_doc_type
from api.services.extractor import extract_fields, distribute_confidence, EXPECTED_FIELDS
from api.services.email_service import send_usage_alert
from api.services.fraud_detector import run_fraud_checks
from api.services.storage import upload_document_image
from api.services.validator import validate
from api.utils.id_generator import generate_verification_id
from api.utils.image_utils import base64_to_image, validate_file_size, get_file_format

logger = logging.getLogger(__name__)

router = APIRouter()


def _lookup_customer(api_key: str) -> Optional[dict]:
    supabase = get_supabase()
    key_hash = hash_api_key(api_key)
    result = supabase.table("api_keys").select("*, customers(*)").eq("key_hash", key_hash).execute()
    if not result.data:
        return None
    key_record = result.data[0]
    if not key_record.get("is_active"):
        return None
    customer = key_record.get("customers")
    if not customer or not customer.get("is_active"):
        return None
    supabase.table("api_keys").update({"last_used_at": datetime.utcnow().isoformat()}).eq("id", key_record["id"]).execute()
    return {"customer": customer, "api_key_record": key_record}


def _check_quota(customer: dict) -> None:
    if customer.get("current_month_usage", 0) >= customer.get("monthly_quota", 0):
        raise HTTPException(
            status_code=402,
            detail={"error": {"code": "QUOTA_EXCEEDED", "message": "Monthly verification quota reached.", "http_status": 402}},
        )


def run_verification_pipeline(
    image_bytes: bytes,
    file_format: str,
    id_type_hint: str,
    metadata: Optional[dict],
    customer: dict,
    api_key_record: dict,
    api_key: str,
    requesting_ip: str,
) -> KYCVerifyResponse:
    start_time = time.time()

    if not validate_file_size(image_bytes, settings.max_image_size_mb):
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "IMAGE_TOO_LARGE", "message": f"Image exceeds {settings.max_image_size_mb}MB limit.", "http_status": 400}},
        )

    if file_format not in ("jpeg", "png", "pdf"):
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "IMAGE_FORMAT_UNSUPPORTED", "message": "Unsupported format. Use JPEG, PNG, or PDF.", "http_status": 400}},
        )

    try:
        processed_image = preprocess(image_bytes, is_pdf=(file_format == "pdf"))
    except ImageQualityError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "IMAGE_QUALITY_TOO_LOW", "message": str(e), "http_status": 400}},
        )

    llm_result = extract_fields(processed_image, id_type_hint)

    document_type = resolve_doc_type(
        llm_result.get("raw_text", ""),
        id_type_hint if llm_result.get("document_type") == "UNKNOWN" else None,
        llm_result.get("confidence", 0.0),
    )
    if llm_result.get("document_type") != "UNKNOWN":
        document_type = llm_result["document_type"]

    ocr_confidence = llm_result.get("confidence", 0.0)
    fields_raw = llm_result.get("fields", {})

    if document_type == "UNKNOWN" and ocr_confidence < settings.min_classifier_confidence:
        raise HTTPException(
            status_code=422,
            detail={"error": {"code": "DOC_TYPE_UNCLEAR", "message": "Cannot determine document type with sufficient confidence.", "http_status": 422}},
        )

    if not fields_raw:
        logger.warning(f"No fields extracted from {document_type}. raw_text={llm_result.get('raw_text', '')[:300]}")
        # Still return partial result instead of failing hard
        fields_raw = {"raw_content": llm_result.get("raw_text", "No text extracted")[:500]}

    fields_out = distribute_confidence(fields_raw, ocr_confidence, document_type)
    validation_result = validate(fields_raw, document_type)
    fraud_check = run_fraud_checks(processed_image, fields_raw, document_type, ocr_confidence)

    is_authentic = fraud_check.status == "AUTHENTIC"
    processing_time_ms = int((time.time() - start_time) * 1000)

    verification_id = generate_verification_id()
    supabase = get_supabase()
    api_key_prefix = api_key[:15]
    document_image_path = f"{customer['id']}/{verification_id}.{file_format}"

    verification_data = {
        "id": verification_id,
        "customer_id": customer["id"],
        "api_key_id": api_key_record["id"] if api_key_record else None,
        "reference_id": metadata.get("reference_id") if metadata else None,
        "document_type": document_type,
        "status": "COMPLETED",
        "is_authentic": is_authentic,
        "authentication_score": fraud_check.score,
        "authentication_status": fraud_check.status,
        "extracted_fields": {k: v.model_dump() for k, v in fields_out.items()},
        "validation_result": validation_result.model_dump(),
        "fraud_signals": fraud_check.signals_detected,
        "fraud_check_result": fraud_check.model_dump(),
        "processing_time_ms": processing_time_ms,
        "model_version": "ovisocr2-1.0",
        "requesting_ip": requesting_ip,
        "document_image_path": document_image_path,
    }

    try:
        supabase.table("verifications").insert(verification_data).execute()
    except Exception as e:
        logger.error(f"Failed to save verification {verification_id}: {e}")

    environment = api_key_record.get("environment") if api_key_record else "live"
    if environment != "test":
        new_usage = customer.get("current_month_usage", 0) + 1
        try:
            supabase.table("customers").update({
                "current_month_usage": new_usage
            }).eq("id", customer["id"]).execute()
            if new_usage >= customer.get("monthly_quota", 0) * 0.8:
                customer["current_month_usage"] = new_usage
                send_usage_alert(customer)
        except Exception as e:
            logger.error(f"Failed to update usage for customer {customer['id']}: {e}")

    audit_record_id = create_audit_record(
        verification_id=verification_id,
        customer_id=customer["id"],
        customer_name=customer.get("company_name", ""),
        document_type=document_type,
        is_authentic=is_authentic,
        authentication_status=fraud_check.status,
        extracted_fields=verification_data.get("extracted_fields"),
        validation_result=validation_result.model_dump(),
        requesting_ip=requesting_ip,
        api_key_prefix=api_key_prefix,
    )

    logger.info(
        f"verification_id={verification_id} "
        f"document_type={document_type} "
        f"status=COMPLETED "
        f"processing_time_ms={processing_time_ms}"
    )

    return KYCVerifyResponse(
        verification_id=verification_id,
        status="COMPLETED",
        timestamp=datetime.utcnow(),
        document_type=document_type,
        is_authentic=is_authentic,
        authentication_score=fraud_check.score,
        authentication_status=fraud_check.status,
        fields=fields_out if fields_out else None,
        validation=validation_result,
        fraud_check=fraud_check,
        raw_content=llm_result.get("raw_content", llm_result.get("raw_text", "")),
        metadata={
            "reference_id": metadata.get("reference_id") if metadata else None,
            "processing_time_ms": processing_time_ms,
        },
        audit_record_id=audit_record_id,
    )


@router.post("/verify", response_model=KYCVerifyResponse)
async def verify_kyc(
    request: Request,
    body: KYCVerifyRequest,
    background_tasks: BackgroundTasks,
    x_forwarded_for: Optional[str] = Header(None),
    auth: dict = Depends(get_auth_context),
    _: None = Depends(check_rate_limit),
):
    customer = auth.get("customer")
    if not customer:
        raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_CUSTOMER_INACTIVE", "message": "No customer record found", "http_status": 401}})

    if auth["auth_type"] == "jwt":
        _check_quota(customer)
        api_key_record = None
        api_key_value = f"jwt:{auth['user']['email']}"
    else:
        api_key_record = auth["api_key_record"]
        api_key_value = auth["api_key"]
        if api_key_record.get("environment") != "test":
            _check_quota(customer)

    request.state.customer_id = customer["id"]
    request.state.plan_id = customer.get("plan_id", "starter")

    image_bytes = base64_to_image(body.image_base64)
    file_format = get_file_format(image_bytes)
    requesting_ip = x_forwarded_for or (request.client.host if request.client else "unknown")

    response = run_verification_pipeline(
        image_bytes=image_bytes,
        file_format=file_format,
        id_type_hint=body.id_type,
        metadata=body.metadata.model_dump() if body.metadata else None,
        customer=customer,
        api_key_record=api_key_record,
        api_key=api_key_value,
        requesting_ip=requesting_ip,
    )

    document_image_path = f"{customer['id']}/{response.verification_id}.{file_format}"
    background_tasks.add_task(
        upload_document_image, image_bytes, response.verification_id, customer["id"], file_format
    )

    return response


@router.post("/batch")
async def verify_kyc_batch(
    request: Request,
    body: list[KYCVerifyRequest],
    background_tasks: BackgroundTasks,
    x_forwarded_for: Optional[str] = Header(None),
    auth: dict = Depends(get_auth_context),
    _: None = Depends(check_rate_limit),
):
    customer = auth.get("customer")
    if not customer:
        raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_CUSTOMER_INACTIVE", "message": "No customer record found", "http_status": 401}})

    if auth["auth_type"] == "jwt":
        api_key_record = None
        api_key_value = f"jwt:{auth['user']['email']}"
    else:
        api_key_record = auth["api_key_record"]
        api_key_value = auth["api_key"]

    if len(body) > settings.batch_max_files:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": "BATCH_SIZE_EXCEEDED",
                    "message": f"Batch size exceeds maximum of {settings.batch_max_files}. Up to 10 coming soon.",
                    "http_status": 400,
                }
            },
        )

    if not body:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "BATCH_EMPTY", "message": "Batch must contain at least 1 document", "http_status": 400}},
        )

    environment = api_key_record.get("environment") if api_key_record else "live"
    if environment != "test":
        batch_quota_needed = len(body)
        remaining = customer.get("monthly_quota", 0) - customer.get("current_month_usage", 0)
        if remaining < batch_quota_needed:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": {
                        "code": "BATCH_QUOTA_EXCEEDED",
                        "message": f"Batch requires {batch_quota_needed} quota units but only {remaining} remaining",
                        "http_status": 402,
                    }
                },
            )

    requesting_ip = x_forwarded_for or (request.client.host if request.client else "unknown")
    results = []
    errors = []

    for idx, item in enumerate(body):
        try:
            image_bytes = base64_to_image(item.image_base64)
            file_format = get_file_format(image_bytes)
            result = run_verification_pipeline(
                image_bytes=image_bytes,
                file_format=file_format,
                id_type_hint=item.id_type,
                metadata=item.metadata.model_dump() if item.metadata else None,
                customer=customer,
                api_key_record=api_key_record,
                api_key=api_key_value,
                requesting_ip=requesting_ip,
            )
            background_tasks.add_task(
                upload_document_image, image_bytes, result.verification_id, customer["id"], file_format
            )
            results.append({"index": idx, "status": "COMPLETED", "result": result.model_dump()})
        except HTTPException as e:
            errors.append({"index": idx, "status": "FAILED", "error": e.detail})
        except Exception as e:
            logger.error(f"Batch item {idx} failed: {e}")
            errors.append({"index": idx, "status": "FAILED", "error": {"code": "INTERNAL_ERROR", "message": str(e), "http_status": 500}})

    return {"results": results, "errors": errors, "total": len(body), "completed": len(results), "failed": len(errors)}
