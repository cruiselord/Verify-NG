import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from api.config import settings
from api.models.database import get_supabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def check_database():
    supabase = get_supabase()
    tables = ["customers", "api_keys", "verifications", "audit_records", "usage_events"]
    for table in tables:
        try:
            result = supabase.table(table).select("count(*)", count="exact").limit(1).execute()
            logger.info(f"Table '{table}' exists ✓")
        except Exception as e:
            logger.error(f"Table '{table}' MISSING: {e}")
            return False
    return True


def create_storage_buckets():
    supabase = get_supabase()
    headers = {
        "apikey": settings.supabase_service_key,
        "Authorization": f"Bearer {settings.supabase_service_key}",
    }

    import httpx

    buckets = [
        {
            "id": "verification-images",
            "name": "verification-images",
            "public": False,
            "allowed_mime_types": ["image/jpeg", "image/png", "application/pdf"],
            "file_size_limit": 10485760,
        },
        {
            "id": "model-weights",
            "name": "model-weights",
            "public": False,
            "allowed_mime_types": ["application/octet-stream", "application/x-pytorch"],
            "file_size_limit": 524288000,
        },
    ]

    for bucket in buckets:
        bucket_id = bucket["id"]
        try:
            result = supabase.storage.get_bucket(bucket_id)
            logger.info(f"Bucket '{bucket_id}' already exists, updating...")
            supabase.storage.update_bucket(bucket_id, bucket)
        except Exception:
            logger.info(f"Creating bucket '{bucket_id}'...")
            try:
                resp = httpx.post(
                    f"{settings.supabase_url}/storage/v1/bucket",
                    headers=headers,
                    json=bucket,
                )
                if resp.status_code in (200, 201):
                    logger.info(f"Created bucket '{bucket_id}' ✓")
                elif resp.status_code == 409:
                    logger.info(f"Bucket '{bucket_id}' already exists ✓")
                else:
                    logger.error(f"Failed to create '{bucket_id}': {resp.status_code} {resp.text}")
            except Exception as e:
                logger.error(f"Failed to create '{bucket_id}': {e}")


def create_storage_rls_policies():
    print("\nRun this SQL in Supabase Dashboard > SQL Editor:\n")
    print("""
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('verification-images', 'verification-images', false, 10485760, ARRAY['image/jpeg'::text, 'image/png'::text, 'application/pdf'::text])
ON CONFLICT (id) DO NOTHING;

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('model-weights', 'model-weights', false, 524288000, ARRAY['application/octet-stream'::text, 'application/x-pytorch'::text])
ON CONFLICT (id) DO NOTHING;

CREATE POLICY "Service role can read verification-images"
ON storage.objects FOR SELECT
TO service_role
USING (bucket_id = 'verification-images');

CREATE POLICY "Service role can insert verification-images"
ON storage.objects FOR INSERT
TO service_role
WITH CHECK (bucket_id = 'verification-images');

CREATE POLICY "Service role can delete verification-images"
ON storage.objects FOR DELETE
TO service_role
USING (bucket_id = 'verification-images');

CREATE POLICY "Service role can read model-weights"
ON storage.objects FOR SELECT
TO service_role
USING (bucket_id = 'model-weights');

CREATE POLICY "Service role can insert model-weights"
ON storage.objects FOR INSERT
TO service_role
WITH CHECK (bucket_id = 'model-weights');
""")


if __name__ == "__main__":
    logger.info("Checking database...")
    db_ok = check_database()

    logger.info("\nSetting up storage buckets...")
    create_storage_buckets()

    if db_ok:
        logger.info("\n✓ Database is ready")
    else:
        logger.warning("\nSome tables are missing. Run the migration SQL first.")

    create_storage_rls_policies()
