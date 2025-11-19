from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from ..config import get_settings
from ..models.job_store import job_store
from ..services.pipeline import process_document
from ..utils.storage import storage_manager
from ..workers.tasks import process_document_task


router = APIRouter()
settings = get_settings()
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".png", ".jpg", ".jpeg"}
SUMMARY_MODES = {"adaptive", "short", "structured", "extended"}
PROVIDERS = {"auto", "openrouter", "gemini"}


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    summary_mode: str = Form(default="adaptive"),
    model_provider: str = Form(default="auto"),
):
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing filename")

    summary_mode = summary_mode.lower()
    provider_choice = model_provider.lower()
    if summary_mode not in SUMMARY_MODES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid summary mode")
    if provider_choice not in PROVIDERS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid provider selection")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type")

    file_bytes = await file.read()
    file_size_mb = len(file_bytes) / (1024 * 1024)
    if file_size_mb > settings.max_upload_size_mb:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large")

    record = job_store.create(file.filename)
    stored_path = storage_manager.save_upload(record.job_id, file.filename, file_bytes)

    preferences = {"summary_mode": summary_mode, "provider": provider_choice}
    metadata = {
        "file_path": str(stored_path),
        "stored_filename": file.filename,
        "content_type": file.content_type,
        "size_mb": round(file_size_mb, 2),
        "summary_mode": summary_mode,
        "model_provider": provider_choice,
        "preferences": preferences,
    }

    job_store.update(record.job_id, metadata=metadata)

    # If eager mode is enabled, run task synchronously without Redis
    if settings.celery_always_eager:
        try:
            process_document(record.job_id)
        except Exception as e:
            logger.error("Task execution failed: %s", e, exc_info=True)
            job_store.update(record.job_id, status="error", error=str(e))
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Task execution failed")
    else:
        # Queue task via Celery (requires Redis)
        try:
            task_result = process_document_task.delay(record.job_id)
        except Exception as e:
            logger.error("Failed to queue task: %s", e, exc_info=True)
            job_store.update(record.job_id, status="error", error="Failed to queue task. Is Redis running?")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Task queue unavailable. Please ensure Redis is running or set CELERY_ALWAYS_EAGER=1",
            )

    logger.info("Queued job %s with summary_mode=%s provider=%s", record.job_id, summary_mode, provider_choice)
    return {"job_id": record.job_id}

