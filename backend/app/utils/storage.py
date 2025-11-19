from __future__ import annotations

from pathlib import Path
from typing import Optional

from ..config import get_settings


try:
    import boto3
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    boto3 = None


settings = get_settings()


class StorageManager:
    """
    Manage persisted uploads. Files are always stored locally per-job so the
    pipeline can stream them from disk. When `storage_backend` is `s3`, files
    are additionally mirrored to the configured bucket.
    """

    def __init__(self) -> None:
        self.base_path = settings.storage_jobs_path
        self._s3_client = None
        if settings.storage_backend == "s3":
            if boto3 is None:
                raise RuntimeError("boto3 is required for S3 storage_backend")
            if not settings.storage_bucket:
                raise RuntimeError("storage_bucket must be set for S3 backend")
            self._s3_client = boto3.client("s3")

    def job_dir(self, job_id: str) -> Path:
        job_dir = self.base_path / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_dir

    def save_upload(self, job_id: str, filename: str, payload: bytes) -> Path:
        path = self.job_dir(job_id) / filename
        path.write_bytes(payload)
        if self._s3_client:
            self._s3_client.upload_file(str(path), settings.storage_bucket, self._s3_key(job_id, filename))
        return path

    def ensure_local(self, job_id: str, filename: str) -> Path:
        path = self.job_dir(job_id) / filename
        if path.exists() or not self._s3_client:
            return path
        self._s3_client.download_file(settings.storage_bucket, self._s3_key(job_id, filename), str(path))
        return path

    def _s3_key(self, job_id: str, filename: str) -> str:
        return f"jobs/{job_id}/{filename}"


storage_manager = StorageManager()


