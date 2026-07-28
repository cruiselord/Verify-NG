from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    app_env: str = "development"
    app_name: str = "VerifyNG"
    app_version: str = "1.0.0"
    secret_key: str = "replace-with-random-64-char-string"

    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_key: str = ""

    upstash_redis_rest_url: str = ""
    upstash_redis_rest_token: str = ""

    model_dir: str = "./api/ml/weights"
    donut_base_model: str = "naver-clova-ix/donut-base"
    fraud_model_filename: str = "fraud_detector_v1.pth"
    classifier_model_filename: str = "doc_classifier_v1.pth"
    inference_device: str = "cpu"
    min_classifier_confidence: float = 0.80
    low_field_confidence_threshold: float = 0.70

    max_image_size_mb: int = 10
    min_image_dimension: int = 300
    target_image_width: int = 960
    target_image_height: int = 1280

    api_rate_limit_starter: int = 10
    api_rate_limit_growth: int = 60
    api_rate_limit_scale: int = 300

    document_bucket: str = "verification-images"
    model_bucket: str = "model-weights"
    document_retention_days: int = 90

    sentry_dsn: str = ""

    fraud_detection_enabled: bool = True
    kyb_enabled: bool = False
    sandbox_mode: bool = False

    lm_studio_url: str = "http://localhost:1234/v1"
    lm_studio_model: str = "ath-maas_ovisocr2"

    supabase_jwt_secret: str = ""

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_tls: bool = True

    batch_max_files: int = 3

    fpdf2_font_path: str = ""


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
