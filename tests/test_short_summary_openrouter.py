import os
import sys

os.environ.setdefault("STORAGE_ROOT", "test_storage")
os.environ.setdefault("CELERY_ALWAYS_EAGER", "1")
# Ensure OpenRouter is treated as configured for this test
os.environ.setdefault("OPENROUTER_API_KEY", "test-openrouter-key")

sys.path.append("backend")

from app.summarization import service
from app.summarization.llm import LLMResponse


def test_short_summary_prefers_openrouter(monkeypatch):
    captured = {}

    class DummyClient:
        def summarize(self, prompt, provider_preference=None, max_tokens=None):
            captured['provider'] = provider_preference
            captured['max_tokens'] = max_tokens
            return LLMResponse(text="A very short summary.", provider=(provider_preference or "fallback"))

    monkeypatch.setattr(service, 'llm_client', DummyClient())

    result = service.summarize_text("DocSummarize " * 50, metadata={"preferences": {"summary_mode": "short"}})

    assert captured.get('provider') == 'openrouter'
    assert captured.get('max_tokens') == 150
    assert result['strategy'] == 'short'
    assert result['provider'] == 'openrouter'
