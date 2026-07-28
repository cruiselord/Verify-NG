from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from api.middleware.auth import get_auth_context
from api.models.database import get_supabase
from api.models.schemas import VerificationListItem

router = APIRouter()


@router.get("/")
async def list_verifications(
    page: int = Query(1, ge=1),
    per_page: int = Query(25, ge=1, le=100),
    status: Optional[str] = None,
    document_type: Optional[str] = None,
    reference_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    auth: dict = Depends(get_auth_context),
):
    customer_id = auth.get("customer_id")
    if not customer_id:
        raise HTTPException(status_code=401, detail="No customer record found")

    supabase = get_supabase()
    query = supabase.table("verifications").select("*", count="exact").eq("customer_id", customer_id)

    if status:
        query = query.eq("status", status)
    if document_type:
        query = query.eq("document_type", document_type)
    if reference_id:
        query = query.eq("reference_id", reference_id)
    if date_from:
        query = query.gte("created_at", date_from.isoformat())
    if date_to:
        query = query.lte("created_at", date_to.isoformat())

    offset = (page - 1) * per_page
    query = query.order("created_at", desc=True).range(offset, offset + per_page - 1)

    result = query.execute()

    items = [
        VerificationListItem(
            id=v["id"],
            document_type=v["document_type"],
            status=v["status"],
            is_authentic=v.get("is_authentic"),
            created_at=v["created_at"],
            reference_id=v.get("reference_id"),
        )
        for v in (result.data or [])
    ]

    return {
        "items": items,
        "page": page,
        "per_page": per_page,
        "total": result.count if hasattr(result, "count") else len(items),
    }


@router.get("/{verification_id}")
async def get_verification(verification_id: str, auth: dict = Depends(get_auth_context)):
    customer_id = auth.get("customer_id")
    if not customer_id:
        raise HTTPException(status_code=401, detail="No customer record found")

    supabase = get_supabase()
    result = supabase.table("verifications").select("*").eq("id", verification_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Verification not found")

    record = result.data[0]
    if record.get("customer_id") != customer_id:
        raise HTTPException(status_code=404, detail="Verification not found")

    return record
