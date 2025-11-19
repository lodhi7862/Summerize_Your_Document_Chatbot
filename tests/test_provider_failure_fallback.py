import os
import sys

os.environ.setdefault("STORAGE_ROOT", "test_storage")
os.environ.setdefault("CELERY_ALWAYS_EAGER", "1")

sys.path.append("backend")

import httpx
from app.summarization import service
from app.summarization import llm as llm_module


def _make_http_status_error(status_code: int):
    req = httpx.Request("POST", "https://example.invalid")
    resp = httpx.Response(status_code, request=req)
    return httpx.HTTPStatusError(f"{status_code} error", request=req, response=resp)


def test_fallback_when_both_providers_fail(monkeypatch):
    # Ensure settings look like both providers are configured so summarize() will try them
    llm_module.settings.openrouter_api_key = "openrouter-test"
    llm_module.settings.gemini_api_key = "gemini-test"

    # Simulate OpenRouter rate limit (429) and Gemini returning 400
    monkeypatch.setattr(service.llm_client, "_call_openrouter", lambda *a, **k: (_ for _ in ()).throw(_make_http_status_error(429)))
    monkeypatch.setattr(service.llm_client, "_call_gemini", lambda *a, **k: (_ for _ in ()).throw(_make_http_status_error(400)))

    result = service.summarize_text("DocSummarize " * 50, metadata={"preferences": {"summary_mode": "short"}})

    # When both providers fail, we expect the offline fallback to be used
    assert result["strategy"] == "short"
    assert result["provider"] == "fallback"
    assert result["synthesized"] is not None and len(result["synthesized"]) > 0
