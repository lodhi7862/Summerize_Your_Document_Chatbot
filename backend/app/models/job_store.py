from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Optional
from uuid import uuid4

from ..config import get_settings


settings = get_settings()
_STORE_LOCK = Lock()


@dataclass
class JobRecord:
    job_id: str
    filename: str
    status: str = "pending"
    progress: int = 0
    summary: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "filename": self.filename,
            "status": self.status,
            "progress": self.progress,
            "summary": self.summary,
            "metadata": self.metadata,
            "error": self.error,
        }


class JobStore:
    """
    File-based job store. Each job lives under storage/jobs/<job_id>/job.json
    """

    def __init__(self, base_path: Optional[Path] = None):
        self.base_path = base_path or settings.storage_jobs_path
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _job_dir(self, job_id: str) -> Path:
        job_dir = self.base_path / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_dir

    def _job_file(self, job_id: str) -> Path:
        return self._job_dir(job_id) / "job.json"

    def create(self, filename: str, job_id: Optional[str] = None) -> JobRecord:
        new_job_id = job_id or uuid4().hex
        record = JobRecord(job_id=new_job_id, filename=filename)
        self._write(record)
        return record

    def get(self, job_id: str) -> Optional[JobRecord]:
        path = self._job_file(job_id)
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return JobRecord(**data)

    def update(self, job_id: str, **updates: Any) -> JobRecord:
        with _STORE_LOCK:
            record = self.get(job_id)
            if record is None:
                raise ValueError(f"Job {job_id} not found")
            for key, value in updates.items():
                setattr(record, key, value)
            self._write(record)
            return record

    def _write(self, record: JobRecord) -> None:
        path = self._job_file(record.job_id)
        tmp_path = path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as handle:
            json.dump(record.to_dict(), handle, ensure_ascii=False, indent=2)
        tmp_path.replace(path)


job_store = JobStore()

