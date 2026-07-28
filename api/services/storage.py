import logging
from typing import Optional

from api.config import settings
from api.models.database import get_supabase

logger = logging.getLogger(__name__)


def upload_document_image(
    image_bytes: bytes,
    verification_id: str,
    customer_id: str,
    file_format: str,
) -> Optional[str]:
    try:
        supabase = get_supabase()
        path = f"{customer_id}/{verification_id}.{file_format}"
        content_type = f"image/{file_format}" if file_format != "pdf" else "application/pdf"

        supabase.storage.from_(settings.document_bucket).upload(
            path,
            image_bytes,
            file_options={"content-type": content_type},
        )

        logger.info(f"Stored document image at {path}")
        return path
    except Exception as e:
        logger.error(f"Failed to upload document image for {verification_id}: {e}")
        return None
