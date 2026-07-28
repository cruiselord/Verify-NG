import base64
import json
import logging
import secrets
import hashlib
from typing import Optional

from fastapi import Header, HTTPException, Request
from supabase import create_client

from api.config import settings

logger = logging.getLogger(__name__)


API_KEY_PREFIX_LIVE = "vng_live_"
API_KEY_PREFIX_TEST = "vng_test_"


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def _decode_jwt_payload(token: str) -> dict:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return {}
        payload = parts[1]
        payload += "=" * (4 - len(payload) % 4)
        decoded = base64.urlsafe_b64decode(payload)
        return json.loads(decoded)
    except Exception:
        return {}


def generate_api_key(environment: str = "live") -> tuple[str, str]:
    prefix = API_KEY_PREFIX_LIVE if environment == "live" else API_KEY_PREFIX_TEST
    random_part = secrets.token_hex(32)
    raw_key = f"{prefix}{random_part}"
    return raw_key, hash_api_key(raw_key)


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    return hash_api_key(raw_key) == stored_hash


async def get_api_key(authorization: Optional[str] = Header(None)) -> str:
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "AUTH_KEY_INVALID",
                    "message": "Missing Authorization header. Use: Authorization: Bearer {api_key}",
                    "http_status": 401,
                }
            },
        )

    scheme, _, key = authorization.partition(" ")
    if scheme.lower() != "bearer" or not key:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "AUTH_KEY_INVALID",
                    "message": "Invalid Authorization format. Use: Authorization: Bearer {api_key}",
                    "http_status": 401,
                }
            },
        )

    return key


async def get_auth_context(authorization: Optional[str] = Header(None)) -> dict:
    """
    Unified auth dependency: accepts either an API key (vng_test_/vng_live_)
    or a JWT access token (from Supabase Auth email login).
    Returns a dict with either 'api_key' or 'user' set.
    """
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "AUTH_KEY_INVALID", "message": "Missing Authorization header", "http_status": 401}},
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "AUTH_KEY_INVALID", "message": "Invalid Authorization format", "http_status": 401}},
        )

    if token.startswith("vng_test_") or token.startswith("vng_live_"):
        from api.models.database import get_supabase as get_db

        supabase = get_db()
        key_hash = hash_api_key(token)
        result = supabase.table("api_keys").select("*, customers(*)").eq("key_hash", key_hash).execute()
        if not result.data:
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_KEY_INVALID", "message": "Invalid API key", "http_status": 401}})
        key_record = result.data[0]
        if not key_record.get("is_active"):
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_KEY_REVOKED", "message": "API key has been revoked", "http_status": 401}})
        customer = key_record.get("customers")
        if not customer or not customer.get("is_active"):
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_CUSTOMER_INACTIVE", "message": "Account is inactive", "http_status": 401}})
        return {
            "auth_type": "api_key",
            "customer": customer,
            "api_key_record": key_record,
            "api_key": token,
            "customer_id": customer["id"],
            "plan_id": customer.get("plan_id", "starter"),
            "environment": key_record.get("environment", "test"),
        }

    try:
        supabase = create_client(settings.supabase_url, settings.supabase_anon_key)
        user_response = supabase.auth.get_user(token)
        user = user_response.user
        if not user:
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_TOKEN_INVALID", "message": "Token expired or invalid", "http_status": 401}})

        from api.models.database import get_supabase as get_db

        db = get_db()
        customer = None

        jwt_data = _decode_jwt_payload(token)
        user_id = getattr(user, "id", None) or jwt_data.get("sub")
        user_email = (getattr(user, "email", None) or jwt_data.get("email", "") or "").lower()

        try:
            if user_id:
                cust_result = db.table("customers").select("*").eq("auth_user_id", user_id).execute()
                if cust_result.data:
                    customer = cust_result.data[0]
        except Exception:
            pass

        if not customer and user_email:
            emails_to_try = [user_email]
            if getattr(user, "email", None) and user.email.lower() != user_email:
                emails_to_try.append(user.email.lower())
            for e in emails_to_try:
                try:
                    cust_result = db.table("customers").select("*").eq("email", e).execute()
                    if cust_result.data:
                        customer = cust_result.data[0]
                        try:
                            db.table("customers").update({"auth_user_id": user_id}).eq("id", customer["id"]).execute()
                        except Exception:
                            pass
                        break
                except Exception:
                    pass

        if not customer and user_email:
            try:
                display_name = user_email.split("@")[0]
                cust_data = {
                    "company_name": display_name,
                    "email": user_email,
                    "plan_id": "starter",
                    "monthly_quota": settings.api_rate_limit_starter * 100,
                    "current_month_usage": 0,
                }
                cust_result = db.table("customers").insert(cust_data).execute()
                if cust_result.data:
                    customer = cust_result.data[0]
                    try:
                        db.table("customers").update({"auth_user_id": user_id}).eq("id", customer["id"]).execute()
                    except Exception:
                        pass
                    raw_key, hashed = generate_api_key("test")
                    prefix = raw_key[:15] + "..."
                    db.table("api_keys").insert({
                        "customer_id": customer["id"],
                        "key_hash": hashed,
                        "key_prefix": prefix,
                        "name": "Auto-provisioned Key",
                        "environment": "test",
                    }).execute()
            except Exception as e:
                logger.warning(f"Could not auto-provision customer for {user_email}: {e}")

        if not customer:
            logger.warning(f"No customer found. JWT sub={jwt_data.get('sub', 'N/A')} email={user_email}")

        return {
            "auth_type": "jwt",
            "user": {"id": user.id, "email": user.email},
            "customer": customer,
            "customer_id": customer["id"] if customer else None,
            "plan_id": customer.get("plan_id", "starter") if customer else "starter",
        }
    except Exception as e:
        error_msg = str(e)
        if "invalid JWT" in error_msg.lower() or "token" in error_msg.lower():
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_TOKEN_INVALID", "message": "Token expired or invalid", "http_status": 401}})
        raise HTTPException(status_code=500, detail={"error": {"code": "AUTH_ERROR", "message": "Authentication service unavailable", "http_status": 500}})
