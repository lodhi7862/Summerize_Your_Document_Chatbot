import io
import os
import sys

os.environ.setdefault("STORAGE_ROOT", "test_storage")
os.environ.setdefault("CELERY_ALWAYS_EAGER", "1")

sys.path.append("backend")

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_upload_job_flow(tmp_path):
    payload = io.BytesIO(b"This is a tiny test document for DocSummarize.")
    response = client.post(
        "/upload",
        files={"file": ("sample.txt", payload, "text/plain")},
    )
    assert response.status_code == 200
    job_id = response.json()["job_id"]

    job_resp = client.get(f"/jobs/{job_id}")
    data = job_resp.json()
    assert data["status"] == "completed"
    assert data["summary"] is not None
    assert data["metadata"]["word_count"] >= 1
    assert data["metadata"]["summary_mode"] == "adaptive"

