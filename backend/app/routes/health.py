from fastapi import APIRouter

from ..config import get_settings

router = APIRouter()
settings = get_settings()


@router.get("/health")
def health_check():
    """Basic health check endpoint."""
    return {"status": "ok"}


@router.get("/health/detailed")
def detailed_health_check():
    """Detailed health check with configuration and dependency status."""
    import sys
    from pathlib import Path
    
    checks = {
        "status": "ok",
        "python_version": sys.version,
        "storage_root": str(settings.storage_root),
        "storage_root_exists": settings.storage_root.exists(),
        "storage_jobs_path": str(settings.storage_jobs_path),
        "storage_jobs_path_exists": settings.storage_jobs_path.exists(),
        "celery_always_eager": settings.celery_always_eager,
        "has_openrouter_key": bool(settings.openrouter_api_key),
        "has_gemini_key": bool(settings.gemini_api_key),
    }
    
    # Check optional dependencies
    try:
        import fitz
        checks["pymupdf_available"] = True
    except ImportError:
        checks["pymupdf_available"] = False
    
    try:
        import pdfplumber
        checks["pdfplumber_available"] = True
    except ImportError:
        checks["pdfplumber_available"] = False
    
    try:
        import pytesseract
        checks["pytesseract_available"] = True
    except ImportError:
        checks["pytesseract_available"] = False
    
    try:
        from docx import Document
        checks["python_docx_available"] = True
    except ImportError:
        checks["python_docx_available"] = False
    
    return checks

