from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Header

from api.middleware.auth import get_api_key, generate_api_key, hash_api_key
from api.models.database import get_supabase
from api.models.schemas import APIKeyCreateResponse, UsageStats

router = APIRouter()


@router.post("/keys")
async def create_api_key(
    name: Optional[str] = None,
    environment: str = "live",
    api_key: str = Depends(get_api_key),
):
    supabase = get_supabase()
    key_hash = hash_api_key(api_key)

    key_result = supabase.table("api_keys").select("*, customers(*)").eq("key_hash", key_hash).execute()
    if not key_result.data:
        raise HTTPException(status_code=401, detail="Invalid API key")

    customer = key_result.data[0].get("customers")
    if not customer:
        raise HTTPException(status_code=401, detail="Invalid API key")

    raw_key, hashed = generate_api_key(environment)
    prefix = raw_key[:15] + "..."

    new_key_data = {
        "customer_id": customer["id"],
        "key_hash": hashed,
        "key_prefix": prefix,
        "name": name or f"{environment.title()} Key",
        "environment": environment,
    }

    result = supabase.table("api_keys").insert(new_key_data).execute()

    return APIKeyCreateResponse(
        key_id=result.data[0]["id"] if result.data else "",
        key_preview=prefix,
        raw_key=raw_key,
        environment=environment,
        created_at=datetime.utcnow(),
    )


@router.delete("/keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    api_key: str = Depends(get_api_key),
):
    supabase = get_supabase()
    key_hash = hash_api_key(api_key)

    auth_result = supabase.table("api_keys").select("*, customers(*)").eq("key_hash", key_hash).execute()
    if not auth_result.data:
        raise HTTPException(status_code=401, detail="Invalid API key")

    customer = auth_result.data[0].get("customers")

    target = supabase.table("api_keys").select("*").eq("id", key_id).eq("customer_id", customer["id"]).execute()
    if not target.data:
        raise HTTPException(status_code=404, detail="API key not found")

    supabase.table("api_keys").update({"is_active": False, "revoked_at": datetime.utcnow().isoformat()}).eq("id", key_id).execute()

    return {"status": "revoked", "key_id": key_id}


@router.get("/usage")
async def get_usage(api_key: str = Depends(get_api_key)):
    supabase = get_supabase()
    key_hash = hash_api_key(api_key)

    result = supabase.table("api_keys").select("*, customers(*)").eq("key_hash", key_hash).execute()
    if not result.data:
        raise HTTPException(status_code=401, detail="Invalid API key")

    customer = result.data[0].get("customers")
    if not customer:
        raise HTTPException(status_code=401, detail="Invalid API key")

    today = date.today()
    reset_date = date(today.year + (today.month // 12), (today.month % 12) + 1, 1)

    return UsageStats(
        plan=customer.get("plan_id", "starter"),
        monthly_quota=customer.get("monthly_quota", 0),
        used=customer.get("current_month_usage", 0),
        remaining=customer.get("monthly_quota", 0) - customer.get("current_month_usage", 0),
        reset_date=reset_date,
    )
