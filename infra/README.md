## Infrastructure

```bash
cd infra
docker compose up --build
```

Services:
- `frontend` (Vite dev server on port 5173)
- `backend` (FastAPI on port 8000)
- `worker` (Celery task runner)
- `redis` (job queue broker)
- `minio` (optional, enable via `--profile minio`)

Copy `../backend/env.example` to `../backend/.env` (and fill secrets) before running Compose, or export the variables manually.

