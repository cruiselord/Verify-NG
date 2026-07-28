import logging

from api.config import settings
from api.models.database import get_supabase
from api.utils.id_generator import generate_audit_id

logger = logging.getLogger(__name__)


def create_audit_record(
    verification_id: str,
    customer_id: str,
    customer_name: str,
    document_type: str,
    is_authentic: bool | None,
    authentication_status: str | None,
    extracted_fields: dict | None,
    validation_result: dict | None,
    requesting_ip: str | None,
    api_key_prefix: str | None,
) -> str | None:
    try:
        audit_id = generate_audit_id()
        supabase = get_supabase()

        data = {
            "id": audit_id,
            "verification_id": verification_id,
            "customer_id": customer_id,
            "customer_name": customer_name,
            "document_type": document_type,
            "is_authentic": is_authentic,
            "authentication_status": authentication_status,
            "extracted_fields_snapshot": extracted_fields,
            "validation_snapshot": validation_result,
            "requesting_ip": requesting_ip,
            "api_key_prefix": api_key_prefix,
        }

        supabase.table("audit_records").insert(data).execute()
        return audit_id
    except Exception as e:
        logger.error(f"Failed to create audit record for verification {verification_id}: {e}")
        return None
