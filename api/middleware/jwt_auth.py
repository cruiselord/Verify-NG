from typing import Optional

from fastapi import Header, HTTPException, Request
from supabase import create_client

from api.config import settings


async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "AUTH_TOKEN_MISSING", "message": "Missing Authorization header", "http_status": 401}},
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "AUTH_TOKEN_INVALID", "message": "Invalid Authorization format. Use: Bearer {token}", "http_status": 401}},
        )

    try:
        supabase = create_client(settings.supabase_url, settings.supabase_anon_key)
        user_response = supabase.auth.get_user(token)
        if not user_response.user:
            raise HTTPException(status_code=401, detail={"error": {"code": "AUTH_TOKEN_EXPIRED", "message": "Token expired or invalid", "http_status": 401}})
        return {"id": user_response.user.id, "email": user_response.user.email}
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail={"error": {"code": "AUTH_TOKEN_INVALID", "message": str(e), "http_status": 401}},
        )
