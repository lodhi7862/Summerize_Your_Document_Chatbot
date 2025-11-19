from __future__ import annotations

from celery import Celery

from ..config import get_settings


settings = get_settings()

celery_app = Celery(
    "docsummarize",
    broker=settings.celery_broker,
    backend=settings.celery_backend,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    worker_prefetch_multiplier=1,
    task_track_started=True,
    task_always_eager=settings.celery_always_eager,
)

