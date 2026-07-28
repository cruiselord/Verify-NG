import time
from typing import Optional

from fastapi import HTTPException, Request
from upstash_redis import Redis

from api.config import settings

redis: Optional[Redis] = None


def get_redis() -> Redis:
    global redis
    if redis is None:
        redis = Redis(
            url=settings.upstash_redis_rest_url,
            token=settings.upstash_redis_rest_token,
        )
    return redis


def get_rate_limit_for_plan(plan_id: str) -> int:
    limits = {
        "starter": settings.api_rate_limit_starter,
        "growth": settings.api_rate_limit_growth,
        "scale": settings.api_rate_limit_scale,
        "enterprise": settings.api_rate_limit_scale * 2,
    }
    return limits.get(plan_id, settings.api_rate_limit_starter)


async def check_rate_limit(request: Request):
    customer_id = getattr(request.state, "customer_id", None)
    plan_id = getattr(request.state, "plan_id", "starter")

    if customer_id is None:
        return

    r = get_redis()
    minute_timestamp = int(time.time() // 60)
    key = f"rate:{customer_id}:{minute_timestamp}"
    limit = get_rate_limit_for_plan(plan_id)

    current = r.incr(key)
    if current == 1:
        r.expire(key, 90)

    if current > limit:
        retry_after = 60 - (time.time() % 60)
        raise HTTPException(
            status_code=429,
            headers={"Retry-After": str(int(retry_after))},
            detail={
                "error": {
                    "code": "RATE_LIMIT_EXCEEDED",
                    "message": f"Rate limit exceeded. Maximum {limit} requests per minute.",
                    "http_status": 429,
                }
            },
        )
