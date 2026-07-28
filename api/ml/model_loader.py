import logging
import os
from pathlib import Path

from api.config import settings

logger = logging.getLogger(__name__)


def ensure_weights_dir():
    weights_dir = Path(settings.model_dir)
    weights_dir.mkdir(parents=True, exist_ok=True)
    return weights_dir


def download_model_weights(supabase_client=None):
    if supabase_client is None:
        from api.models.database import get_supabase
        supabase_client = get_supabase()

    weights_dir = ensure_weights_dir()
    model_files = [
        settings.fraud_model_filename,
        settings.classifier_model_filename,
    ]

    for filename in model_files:
        local_path = weights_dir / filename
        if local_path.exists():
            logger.info(f"Model weights already exist: {filename}")
            continue

        try:
            data = supabase_client.storage.from_(settings.model_bucket).download(filename)
            with open(local_path, "wb") as f:
                f.write(data)
            logger.info(f"Downloaded model weights: {filename}")
        except Exception as e:
            logger.warning(f"Could not download {filename} from storage: {e}")
            logger.warning(f"Model will use heuristic fallback only.")


def get_model_path(filename: str) -> str:
    return str(Path(settings.model_dir) / filename)
