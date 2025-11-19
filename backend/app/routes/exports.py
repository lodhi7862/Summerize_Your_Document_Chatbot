from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse

from ..models.job_store import job_store
from ..utils.exporters import export_summary


router = APIRouter()


@router.post("/summaries/{job_id}/export")
def export_job(job_id: str, format: str = Query("txt", pattern="^(txt|pdf|docx)$")):
    job = job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    if job.summary is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Summary not ready")

    file_path = export_summary(job_id, job.summary, format)
    media_types = {
        "txt": "text/plain",
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    return FileResponse(
        file_path,
        media_type=media_types[format],
        filename=file_path.name,
    )

