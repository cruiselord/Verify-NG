import logging
from datetime import datetime

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Header

from api.config import settings
from api.middleware.jwt_auth import get_current_user
from api.middleware.auth import generate_api_key, hash_api_key
from api.models.database import get_supabase, get_rest

logger = logging.getLogger(__name__)
router = APIRouter()


def _safe_execute_rest(rest, table_name: str, operation: str, data: dict = None, filters: dict = None) -> dict | list | None:
    try:
        query = rest.table(table_name)
        if operation == "insert" and data:
            result = query.insert(data).execute()
            return result.data[0] if result.data else None
        elif operation == "select" and filters:
            q = query.select("*")
            for k, v in filters.items():
                q = q.eq(k, v)
            result = q.execute()
            return result.data if result.data else []
        elif operation == "select_first" and filters:
            q = query.select("*")
            for k, v in filters.items():
                q = q.eq(k, v)
            result = q.execute()
            return result.data[0] if result.data else None
        return None
    except Exception as e:
        logger.debug(f"Table {table_name}/{operation} not available: {e}")
        return None


@router.post("/signup")
async def signup(body: dict):
    email = body.get("email", "").strip().lower()
    password = body.get("password", "")
    company_name = body.get("company_name", "").strip()
    display_name = body.get("display_name", "").strip() or company_name or email.split("@")[0]
    use_case = body.get("use_case", "").strip()
    referral_source = body.get("referral_source", "").strip()
    company_size = body.get("company_size", "").strip()

    if not email or not password:
        raise HTTPException(status_code=400, detail={"error": {"code": "VALIDATION_ERROR", "message": "Email and password are required", "http_status": 400}})

    if len(password) < 8:
        raise HTTPException(status_code=400, detail={"error": {"code": "VALIDATION_ERROR", "message": "Password must be at least 8 characters", "http_status": 400}})

    auth_supabase = get_supabase()
    rest = get_rest()

    try:
        auth_response = auth_supabase.auth.sign_up({"email": email, "password": password})
        user = auth_response.user
        if not user:
            raise HTTPException(status_code=400, detail={"error": {"code": "SIGNUP_FAILED", "message": "Failed to create user", "http_status": 400}})
    except Exception as e:
        error_msg = str(e)
        if "already registered" in error_msg.lower():
            raise HTTPException(status_code=409, detail={"error": {"code": "EMAIL_EXISTS", "message": "An account with this email already exists", "http_status": 409}})
        raise HTTPException(status_code=400, detail={"error": {"code": "SIGNUP_FAILED", "message": error_msg, "http_status": 400}})

    raw_key, hashed = generate_api_key("test")
    prefix = raw_key[:15] + "..."

    customer_data = {
        "company_name": company_name or display_name,
        "email": email,
        "display_name": display_name,
        "plan_id": "starter",
        "monthly_quota": settings.api_rate_limit_starter * 100,
        "current_month_usage": 0,
    }

    extras = {}
    if use_case:
        extras["use_case"] = use_case
    if referral_source:
        extras["referral_source"] = referral_source
    if company_size:
        extras["company_size"] = company_size

    customer = None
    for attempt_data in [
        {**customer_data, **extras, "auth_user_id": user.id},
        {**customer_data, **extras},
        customer_data,
    ]:
        try:
            r = rest.table("customers").insert(attempt_data).execute()
            if r.data:
                customer = r.data[0]
                break
        except Exception:
            continue

    if not customer:
        raise HTTPException(status_code=500, detail={"error": {"code": "CUSTOMER_CREATE_FAILED", "message": "Failed to create customer record", "http_status": 500}})

    try:
        rest.table("customers").update({"auth_user_id": user.id}).eq("id", customer["id"]).execute()
    except Exception:
        pass

    rest.table("api_keys").insert({
        "customer_id": customer["id"],
        "key_hash": hashed,
        "key_prefix": prefix,
        "name": "Default Test Key",
        "environment": "test",
    }).execute()

    try:
        rest.table("team_members").insert({
            "customer_id": customer["id"],
            "auth_user_id": user.id,
            "email": email,
            "display_name": display_name,
            "role": "admin",
            "joined_at": datetime.utcnow().isoformat(),
        }).execute()
    except Exception:
        pass

    return {
        "user": {"id": user.id, "email": email},
        "customer": {
            "id": customer["id"],
            "company_name": customer.get("company_name", display_name),
            "plan_id": customer.get("plan_id", "starter"),
        },
        "api_key": {
            "raw_key": raw_key,
            "prefix": prefix,
            "environment": "test",
        },
    }


@router.post("/login")
async def login(body: dict):
    email = body.get("email", "").strip().lower()
    password = body.get("password", "")

    if not email or not password:
        raise HTTPException(status_code=400, detail={"error": {"code": "VALIDATION_ERROR", "message": "Email and password are required", "http_status": 400}})

    auth_supabase = get_supabase()
    rest = get_rest()

    try:
        auth_response = auth_supabase.auth.sign_in_with_password({"email": email, "password": password})
        session = auth_response.session
        user = auth_response.user
        if not session or not user:
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_FAILED", "message": "Invalid credentials", "http_status": 401}})
    except Exception as e:
        error_msg = str(e)
        if "invalid login credentials" in error_msg.lower():
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_FAILED", "message": "Invalid email or password", "http_status": 401}})
        raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_FAILED", "message": error_msg, "http_status": 401}})

    customer = _safe_execute_rest(rest, "customers", "select_first", filters={"auth_user_id": user.id})
    if not customer:
        customer = _safe_execute_rest(rest, "customers", "select_first", filters={"email": email})

    return {
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "expires_at": session.expires_at,
        "user": {"id": user.id, "email": email},
        "customer": customer,
    }


@router.post("/provision-key")
async def provision_key(
    current_user: dict = Depends(get_current_user),
    authorization: Optional[str] = Header(None),
):
    from api.middleware.auth import _decode_jwt_payload
    rest = get_rest()

    customer = _safe_execute_rest(rest, "customers", "select_first", filters={"auth_user_id": current_user["id"]})
    if not customer:
        customer = _safe_execute_rest(rest, "customers", "select_first", filters={"email": current_user.get("email")})
    if not customer:
        raw_token = (authorization or "").replace("Bearer ", "").strip()
        jwt_email = _decode_jwt_payload(raw_token).get("email", "")
        if jwt_email:
            customer = _safe_execute_rest(rest, "customers", "select_first", filters={"email": jwt_email.lower()})
    if not customer:
        raise HTTPException(status_code=404, detail={"error": {"code": "CUSTOMER_NOT_FOUND", "message": "No customer record found", "http_status": 404}})

    raw_key, hashed = generate_api_key("test")
    prefix = raw_key[:15] + "..."

    try:
        rest.table("api_keys").insert({
            "customer_id": customer["id"],
            "key_hash": hashed,
            "key_prefix": prefix,
            "name": "Dashboard Key",
            "environment": "test",
        }).execute()
    except Exception as e:
        raise HTTPException(status_code=500, detail={"error": {"code": "KEY_CREATE_FAILED", "message": str(e), "http_status": 500}})

    return {
        "raw_key": raw_key,
        "prefix": prefix,
        "environment": "test",
    }


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    return {"status": "logged_out"}


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    rest = get_rest()

    customer = _safe_execute_rest(rest, "customers", "select_first", filters={"auth_user_id": current_user["id"]})
    if not customer:
        customer = _safe_execute_rest(rest, "customers", "select_first", filters={"email": current_user["email"]})

    membership = _safe_execute_rest(rest, "team_members", "select", filters={"auth_user_id": current_user["id"]}) or []

    keys = []
    api_keys_data = None
    if customer:
        try:
            api_keys_data = rest.table("api_keys").select("id, key_prefix, name, environment, is_active, last_used_at, created_at").eq("customer_id", customer["id"]).execute()
            keys = api_keys_data.data if api_keys_data.data else []
        except Exception:
            keys = []

    usage_count = 0
    if customer:
        try:
            usage_result = rest.table("usage_events").select("*").eq("customer_id", customer["id"]).execute()
            usage_count = len(usage_result.data) if usage_result.data else 0
        except Exception:
            usage_count = customer.get("current_month_usage", 0)

    return {
        "user": {"id": current_user["id"], "email": current_user["email"]},
        "customer": customer,
        "team_members": membership,
        "api_keys": keys,
        "current_month_usage": usage_count,
    }
