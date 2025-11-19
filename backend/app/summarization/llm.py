from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Deque, Dict, Optional

import httpx

from ..config import get_settings


logger = logging.getLogger(__name__)


settings = get_settings()

SYSTEM_PROMPT = (
    "You are an expert summarizer. Your task is to produce adaptive summaries "
    "depending on document length.\n\n"
    "For short documents:\n- Produce a short summary (3–6 sentences or ~60 words).\n\n"
    "For research papers or long documents:\n- Produce a structured summary "
    "(100–300 words or up to 1 page) with headings such as:\n"
    "  Overview, Problem Statement, Methodology, Findings, Discussion, Conclusion.\n\n"
    "For extremely long documents:\n- Summarize each major section with 1–3 sentences, "
    "then produce a final 1-page synthesis.\n\nWrite clearly, avoid hallucinations, "
    "preserve accuracy. Do not add content not present in the text."
)


@dataclass
class LLMResponse:
    text: str
    provider: str
    offline: bool = False


class LLMClient:
    """
    Thin wrapper around OpenRouter (primary) with Gemini fallback
    and deterministic graceful degradation for offline development.
    """

    def __init__(self) -> None:
        self._http = httpx.Client(timeout=settings.request_timeout)
        self._request_log: Deque[float] = deque()

    def summarize(
        self,
        prompt: str,
        provider_preference: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        choice = (provider_preference or "auto").lower()
        
        # If explicitly requested, try that provider first
        if choice == "openrouter" and settings.openrouter_api_key:
            try:
                return self._with_retry(lambda: self._call_openrouter(prompt, max_tokens))
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and settings.gemini_api_key:
                    # Rate limited, fallback to Gemini. If Gemini fails, return offline fallback.
                    try:
                        return self._with_retry(lambda: self._call_gemini(prompt))
                    except Exception as exc:  # pragma: no cover - runtime provider failures
                        logger.warning("OpenRouter rate-limited and Gemini failed: %s", exc)
                        provider_name = "openrouter" if settings.openrouter_api_key else ("gemini" if settings.gemini_api_key else "fallback")
                        return LLMResponse(text=_fallback_summary(prompt), provider=provider_name, offline=True)
                raise
        
        if choice == "gemini" and settings.gemini_api_key:
            return self._with_retry(lambda: self._call_gemini(prompt))

        # Auto mode: try OpenRouter first, fallback to Gemini on rate limit
        if settings.openrouter_api_key:
            try:
                return self._with_retry(lambda: self._call_openrouter(prompt, max_tokens))
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and settings.gemini_api_key:
                    # Rate limited, fallback to Gemini
                    try:
                        return self._with_retry(lambda: self._call_gemini(prompt))
                    except Exception as exc:  # pragma: no cover - runtime provider failures
                        logger.warning("OpenRouter rate-limited and Gemini failed: %s", exc)
                        provider_name = "openrouter" if settings.openrouter_api_key else ("gemini" if settings.gemini_api_key else "fallback")
                        return LLMResponse(text=_fallback_summary(prompt), provider=provider_name, offline=True)
                raise
        
        if settings.gemini_api_key:
            try:
                return self._with_retry(lambda: self._call_gemini(prompt))
            except Exception as exc:  # pragma: no cover - runtime provider failures
                # Log the provider error and return an offline fallback summary
                logger.warning("Both providers failed; using offline fallback: %s", exc)
                provider_name = "openrouter" if settings.openrouter_api_key else ("gemini" if settings.gemini_api_key else "fallback")
                return LLMResponse(text=_fallback_summary(prompt), provider=provider_name, offline=True)

        # No provider configured -> use offline summary
        provider_name = "openrouter" if settings.openrouter_api_key else ("gemini" if settings.gemini_api_key else "fallback")
        return LLMResponse(text=_fallback_summary(prompt), provider=provider_name, offline=True)

    def _call_openrouter(self, prompt: str, max_tokens: Optional[int] = None) -> LLMResponse:
        headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "HTTP-Referer": "https://docsummarize.local",
            "X-Title": settings.app_name,
        }
        payload = {
            "model": settings.openrouter_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        }
        # If a max token limit was provided, include it in the OpenRouter payload
        if max_tokens is not None:
            try:
                payload["max_tokens"] = int(max_tokens)
            except (TypeError, ValueError):
                pass
        response = self._http.post(
            f"{settings.openrouter_base_url}/chat/completions",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        text = data["choices"][0]["message"]["content"]
        return LLMResponse(text=text, provider="openrouter")

    def _call_gemini(self, prompt: str) -> LLMResponse:
        # Normalize model setting so callers can set either
        # - "gemini-1.5-flash" or
        # - "models/gemini-1.5-flash"
        model = settings.gemini_model
        if model.startswith("models/"):
            model = model.split("/", 1)[1]

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={settings.gemini_api_key}"
        )
        # Try a few payload shapes to cope with API surface differences across
        # Generative Language API versions and client libraries. If one payload
        # shape returns 400, try the next. Log the response body on error to aid
        # debugging.
        tried_payloads = [
            # v1beta expects a 'contents' array with role/user/content objects
            {"contents": [
                {"role": "user", "parts": [{"text": SYSTEM_PROMPT + "\n\n" + prompt}]}
            ]},
            # older shape used by some examples in this repo
            {"contents": [{"parts": [{"text": SYSTEM_PROMPT}]}, {"parts": [{"text": prompt}]}]},
            # alternative single-input shape
            {"input": {"text": SYSTEM_PROMPT + "\n\n" + prompt}},
            # another common shape seen in examples
            {"prompt": {"text": SYSTEM_PROMPT + "\n\n" + prompt}},
        ]

        last_error: Optional[Exception] = None
        for payload in tried_payloads:
            try:
                response = self._http.post(url, json=payload)
                # If the API returns a 4xx/5xx, raise to trigger the outer retry
                response.raise_for_status()
                data = response.json()

                # Try multiple ways to extract text from the response
                text = None
                # v1beta-style candidates
                if isinstance(data.get("candidates"), list):
                    try:
                        text = data["candidates"][0]["content"]["parts"][0]["text"]
                    except Exception:
                        pass
                # some variants return 'output' or 'reply'
                if not text:
                    # flattened output
                    if isinstance(data.get("output"), list):
                        try:
                            text = data["output"][0]["content"][0]["text"]
                        except Exception:
                            pass
                if not text:
                    # last resort: attempt to find any string in the JSON
                    def _find_first_str(node):
                        if isinstance(node, str):
                            return node
                        if isinstance(node, list):
                            for item in node:
                                res = _find_first_str(item)
                                if res:
                                    return res
                        if isinstance(node, dict):
                            for v in node.values():
                                res = _find_first_str(v)
                                if res:
                                    return res
                        return None

                    text = _find_first_str(data)

                if not text:
                    raise RuntimeError(f"Could not parse Gemini response: {data}")

                return LLMResponse(text=text, provider="gemini")
            except httpx.HTTPStatusError as exc:
                # Log the response body for diagnostics on 4xx/5xx
                try:
                    body = exc.response.text
                except Exception:
                    body = "<unreadable>"
                logger.warning("Gemini attempt failed (status=%s): %s", exc.response.status_code, body)
                last_error = exc
                # try next payload shape
                continue
            except Exception as exc:  # pragma: no cover - defensive
                logger.exception("Unexpected error calling Gemini: %s", exc)
                last_error = exc
                continue

        # If none of the payloads worked, raise the last error so callers can
        # handle it (and possibly fallback to a local summary).
        if last_error:
            raise last_error
        raise RuntimeError("Gemini request failed with unknown error")

    def _with_retry(self, func: Callable[[], LLMResponse]) -> LLMResponse:
        delay = 1.0
        last_error: Optional[Exception] = None
        max_retries = max(1, settings.llm_max_retries)
        
        for attempt in range(max_retries):
            try:
                self._acquire_slot()
                return func()
            except httpx.HTTPStatusError as exc:
                # Handle rate limiting with longer delays
                if exc.response.status_code == 429:
                    # Extract retry-after header if available
                    retry_after = exc.response.headers.get("retry-after")
                    if retry_after:
                        try:
                            delay = float(retry_after) + 1.0
                        except ValueError:
                            delay = min(60.0, delay * 2)  # Cap at 60 seconds
                    else:
                        delay = min(30.0, delay * 2)  # Exponential backoff, cap at 30s
                    
                    if attempt < max_retries - 1:
                        logger.warning(
                            "Rate limited (429), retrying in %.1fs (attempt %d/%d)",
                            delay, attempt + 1, max_retries
                        )
                        time.sleep(delay)
                        last_error = exc
                        continue
                
                last_error = exc
                if attempt < max_retries - 1:
                    time.sleep(delay)
                    delay *= 2
            except httpx.HTTPError as exc:  # pragma: no cover - network heavy
                last_error = exc
                if attempt < max_retries - 1:
                    time.sleep(delay)
                    delay *= 2
        
        if last_error:
            raise last_error
        return func()

    def _acquire_slot(self) -> None:
        limit = settings.rate_limit_per_minute
        if limit <= 0:
            return
        now = time.time()
        window = 60
        while self._request_log and now - self._request_log[0] > window:
            self._request_log.popleft()
        if len(self._request_log) >= limit:
            sleep_for = window - (now - self._request_log[0]) + 0.01
            time.sleep(max(0.0, sleep_for))
            self._acquire_slot()
            return
        self._request_log.append(time.time())


def _fallback_summary(prompt: str) -> str:
    # offline summarization: take first and last sentences with truncation
    content = prompt.split("Summarize the following text according to the adaptive rules above:", 1)[-1]
    sentences = [s.strip() for s in content.replace("\n", " ").split(".") if s.strip()]
    if not sentences:
        return "Summary unavailable."
    if len(sentences) <= 3:
        return ". ".join(sentences[:3])[:400]
    return ". ".join(sentences[:6])[:800]

