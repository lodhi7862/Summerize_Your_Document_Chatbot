# DocSummarize

AI-powered large-document summarizer that pairs a FastAPI backend with a React + Vite frontend. Users can upload PDFs, DOCX, TXT, or images of any size, track job progress, and receive adaptive summaries optimized for the document length. Summaries can be exported as TXT, PDF, or DOCX.

## Key Capabilities
- **Adaptive summarization** (short, structured, extended) driven by document word count or user preference.
- **OCR + text extraction** using pdfplumber/PyMuPDF and Tesseract for scanned PDFs and images.
- **Chunking pipeline** with overlap + Celery workers for large jobs.
- **Model routing** via OpenRouter (DeepSeek) with Gemini fallback and offline summary stub.
- **Export** summaries in TXT, PDF, DOCX with consistent formatting.
- **Job tracking UI** with metadata, status polling, clipboard copy, and configurable settings.

## Project Structure
```
repo/
  backend/   # FastAPI, Celery, summarization pipeline
  frontend/  # React + Vite + Tailwind UI
  infra/     # Docker Compose setup
  tests/     # Unit + integration tests
```

## Environment Variables
Copy `backend/env.example` to `backend/.env` (or export manually) and fill in secrets:

```
OPENROUTER_API_KEY=...         # Optional, enables OpenRouter
OPENROUTER_MODEL=deepseek/deepseek-r1:free
GEMINI_API_KEY=...             # Optional fallback
GEMINI_MODEL=models/gemini-1.5-flash
STORAGE_BACKEND=local          # or s3 (requires STORAGE_BUCKET + AWS creds)
STORAGE_ROOT=storage
STORAGE_BUCKET=
REDIS_URL=redis://redis:6379/0
CELERY_ALWAYS_EAGER=0
RATE_LIMIT_PER_MINUTE=20
LLM_MAX_RETRIES=3
```

Note: For consistently concise "short" summaries, set `OPENROUTER_API_KEY`. The
service prefers OpenRouter for the `short` summary mode when available because
it supports `max_tokens` limits and typically produces briefer outputs.

Set `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` when using the S3 backend. Files are always mirrored locally for processing and uploaded to the configured bucket.

## Local Development

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Set `VITE_API_URL` to target the backend (defaults to `http://localhost:8000`).

### Docker Compose
```bash
cd infra
docker compose up --build
# Enable MinIO mirror if desired:
# docker compose --profile minio up --build
```
Services: FastAPI API, Celery worker, Redis, Vite dev server, optional MinIO.

## Tests
```bash
cd repo
pytest tests/backend_tests.py
pytest tests/integration_tests.py
```
`CELERY_ALWAYS_EAGER=1` is set automatically in the test harness to keep execution synchronous.

## Notes & TODOs
- S3 storage backend uploads/downloads via boto3; add bucket lifecycle rules or KMS encryption as needed.
- OpenRouter/Gemini calls are rate-limited in-process. For production scale, place an API gateway with distributed rate limiting.
- The current LLM fallback is deterministic and intended for local development only.

Enjoy building with DocSummarize! Contributions and refinements are welcome.

