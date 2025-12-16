from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    cors_origins: str = "http://localhost:3000"

    database_url: str = "postgresql+asyncpg://summerizer:summerizer@db:5432/summerizer"
    redis_url: str = "redis://redis:6379/0"

    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"

    jwt_secret_key: str = "dev-change-me-in-production"
    jwt_access_ttl_seconds: int = 3600

    s3_endpoint: str = "http://minio:9000"
    s3_region: str = "us-east-1"
    s3_access_key_id: str = "minioadmin"
    s3_secret_access_key: str = "minioadmin"
    s3_bucket: str = "summerizer"

    google_api_key: str | None = None
    gemini_model: str = "gemini-1.5-flash"
    gemini_embeddings_model: str = "models/text-embedding-004"

    # Legacy OpenAI support
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_embeddings_model: str = "text-embedding-3-small"

    whisper_model: str = "small"

    max_upload_bytes: int = 25 * 1024 * 1024 * 1024  # 25GB default
    multipart_part_size_bytes: int = 20 * 1024 * 1024  # 20MB


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
