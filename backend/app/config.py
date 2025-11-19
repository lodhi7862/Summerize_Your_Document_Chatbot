from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Central application configuration loaded from environment variables.
    """

    app_name: str = "DocSummarize"
    environment: str = Field(default="development")
    storage_backend: str = Field(default="local", pattern="^(local|s3)$")
    storage_root: Path = Path("storage")
    redis_url: str = "redis://redis:6379/0"
    openrouter_api_key: Optional[str] = None
    openrouter_model: str = "deepseek/deepseek-r1:free"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    gemini_api_key: Optional[str] = None
    gemini_model: str = "models/gemini-1.5-flash"
    storage_bucket: Optional[str] = None
    max_upload_size_mb: int = 200
    chunk_max_tokens: int = 1800
    chunk_overlap_ratio: float = 0.05
    summary_small_threshold: int = 4000
    summary_long_threshold: int = 10000
    request_timeout: int = 120
    rate_limit_per_minute: int = 20
    llm_max_retries: int = 3
    celery_broker_url: Optional[str] = None
    celery_result_backend: Optional[str] = None
    celery_always_eager: bool = False
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def storage_jobs_path(self) -> Path:
        return self.storage_root / "jobs"

    @property
    def celery_broker(self) -> str:
        return self.celery_broker_url or self.redis_url

    @property
    def celery_backend(self) -> str:
        return self.celery_result_backend or self.redis_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached instance of settings to avoid repeated parsing.
    """

    settings = Settings()
    settings.storage_root.mkdir(parents=True, exist_ok=True)
    settings.storage_jobs_path.mkdir(parents=True, exist_ok=True)
    return settings

