from __future__ import annotations

from celery import shared_task

from ..services.pipeline import process_document


@shared_task(name="docsummarize.process_document")
def process_document_task(job_id: str) -> bool:
    process_document(job_id)
    return True

