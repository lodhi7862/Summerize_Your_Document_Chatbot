from __future__ import annotations

import logging
from typing import Dict

from ..config import get_settings
from ..models.job_store import job_store
from ..summarization.service import summarize_text
from ..utils.extraction import extract_text
from ..utils.storage import storage_manager


settings = get_settings()
logger = logging.getLogger(__name__)


def process_document(job_id: str) -> Dict[str, object]:
    job = job_store.get(job_id)
    if job is None:
        raise ValueError(f"Job {job_id} not found")

    metadata = dict(job.metadata or {})
    filename = metadata.get("stored_filename") or job.filename

    try:
        source_path = storage_manager.ensure_local(job_id, filename)
        if not source_path.exists():
            raise FileNotFoundError(source_path)

        job_store.update(job_id, status="processing", progress=15, metadata=metadata)
        logger.info("Job %s extraction started for file: %s", job_id, source_path)
        
        try:
            extraction = extract_text(source_path)
        except Exception as e:
            logger.error("Text extraction failed for job %s: %s", job_id, e, exc_info=True)
            raise RuntimeError(f"Text extraction failed: {str(e)}") from e
        
        logger.info("Extraction result: %d words, %s pages", extraction.word_count, extraction.page_count)
        
        if extraction.is_empty:
            error_msg = (
                f"Unable to extract text from {filename}. "
                f"The file may be corrupted, password-protected, or contain only images. "
                f"File size: {source_path.stat().st_size} bytes"
            )
            logger.warning("Empty extraction for job %s: %s", job_id, error_msg)
            raise RuntimeError(error_msg)

        metadata.update(
            {
                "word_count": extraction.word_count,
                "page_count": extraction.page_count,
            }
        )
        job_store.update(job_id, status="summarizing", progress=60, metadata=metadata)

        summary = summarize_text(extraction.text, metadata)
        metadata.update(
            {
                "chunk_count": summary.get("chunk_count"),
                "summary_strategy": summary.get("strategy"),
                "summary_provider": summary.get("provider"),
            }
        )
        job_store.update(job_id, status="completed", progress=100, summary=summary, metadata=metadata)
        logger.info("Job %s completed", job_id)
        return summary
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.exception("Job %s failed", job_id)
        try:
            job_store.update(job_id, status="error", progress=100, error=str(exc), metadata=metadata)
        except Exception as update_err:
            logger.error("Failed to update job status: %s", update_err)
        raise

