import logging
from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sentry_sdk.integrations.fastapi import FastApiIntegration

from api.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting VerifyNG API")
    app.state.models_loaded = True
    logger.info("OvisOCR2 model available via LM Studio at %s", settings.lm_studio_url)
    yield
    logger.info("Shutting down VerifyNG API")


if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        integrations=[FastApiIntegration()],
        send_default_pii=False,
        environment=settings.app_env,
        release=f"verifyng@{settings.app_version}",
        traces_sample_rate=0.25 if settings.app_env == "production" else 1.0,
        profiles_sample_rate=0.1 if settings.app_env == "production" else 0.5,
    )

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "models_loaded": True,
        "version": settings.app_version,
    }


from api.routers import kyc, audit, admin, verifications, sandbox, auth

app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(kyc.router, prefix="/kyc", tags=["KYC"])
app.include_router(audit.router, prefix="/audit", tags=["Audit"])
app.include_router(admin.router, prefix="/account", tags=["Account"])
app.include_router(verifications.router, prefix="/verifications", tags=["Verifications"])
app.include_router(sandbox.router, prefix="/sandbox", tags=["Sandbox"])
