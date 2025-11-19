from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from ..models.job_store import job_store


router = APIRouter()


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = job_store.get(job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job.to_dict()

