from fastapi import APIRouter, Depends, HTTPException

from api.middleware.auth import get_auth_context
from api.models.database import get_supabase

router = APIRouter()


@router.get("/{audit_record_id}")
async def get_audit_record(audit_record_id: str, auth: dict = Depends(get_auth_context)):
    customer_id = auth.get("customer_id")
    if not customer_id:
        raise HTTPException(status_code=401, detail="No customer record found")

    supabase = get_supabase()
    result = supabase.table("audit_records").select("*").eq("id", audit_record_id).execute()

    if not result.data:
        raise HTTPException(status_code=404, detail="Audit record not found")

    record = result.data[0]
    if record.get("customer_id") != customer_id:
        raise HTTPException(status_code=404, detail="Audit record not found")

    return record


@router.get("/{audit_record_id}/pdf")
async def download_audit_pdf(audit_record_id: str, auth: dict = Depends(get_auth_context)):
    customer_id = auth.get("customer_id")
    if not customer_id:
        raise HTTPException(status_code=401, detail="No customer record found")

    supabase = get_supabase()
    result = supabase.table("audit_records").select("*").eq("id", audit_record_id).execute()

    if not result.data:
        raise HTTPException(status_code=404, detail="Audit record not found")

    record = result.data[0]
    if record.get("customer_id") != customer_id:
        raise HTTPException(status_code=404, detail="Audit record not found")

    pdf_lines = [
        "=== VerifyNG Audit Record ===",
        f"Audit ID: {record['id']}",
        f"Verification ID: {record.get('verification_id', 'N/A')}",
        f"Customer: {record.get('customer_name', 'N/A')}",
        f"Document Type: {record.get('document_type', 'N/A')}",
        f"Is Authentic: {record.get('is_authentic', 'N/A')}",
        f"Status: {record.get('authentication_status', 'N/A')}",
        f"Timestamp: {record.get('created_at', 'N/A')}",
        f"Requesting IP: {record.get('requesting_ip', 'N/A')}",
        "---",
        "This is a compliance-ready audit record.",
        "This record is IMMUTABLE and cannot be modified or deleted.",
    ]

    from fastapi.responses import PlainTextResponse
    return PlainTextResponse("\n".join(pdf_lines), media_type="text/plain")
