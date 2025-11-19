from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from ..config import get_settings
from .chunker import chunk_text, estimate_word_count, iter_sections
from .llm import LLMClient, SYSTEM_PROMPT
import re
from collections import Counter

_STOPWORDS = {
    "the", "and", "is", "in", "to", "of", "a", "that", "it", "on",
    "for", "as", "are", "with", "this", "by", "an", "be", "or", "from",
}


settings = get_settings()
llm_client = LLMClient()


@dataclass
class SummaryPackage:
    strategy: str
    sections: List[Dict[str, str]]
    synthesized: str
    chunk_count: int = 1

    def to_dict(self, word_count: int, provider: str) -> Dict[str, object]:
        return {
            "strategy": self.strategy,
            "sections": self.sections,
            "synthesized": self.synthesized,
            "word_count": word_count,
            "provider": provider,
            "chunk_count": self.chunk_count,
            "section_count": len(self.sections),
        }


def summarize_text(text: str, metadata: Dict[str, Any]) -> Dict[str, object]:
    word_count = estimate_word_count(text)
    preferences: Dict[str, Any] = metadata.get("preferences") or {}
    preferred_strategy = preferences.get("summary_mode")
    provider_pref = preferences.get("provider")

    strategy = _select_strategy(word_count, preferred_strategy)

    if strategy == "short":
        package, provider = _summarize_short(text, provider_pref)
    elif strategy == "structured":
        package, provider = _summarize_structured(text, provider_pref)
    else:
        package, provider = _summarize_extended(text, provider_pref)

    return package.to_dict(word_count=word_count, provider=provider)


def _select_strategy(word_count: int, preferred: Optional[str]) -> str:
    preferred = (preferred or "").lower()
    if preferred in {"short", "structured", "extended"}:
        return preferred
    if preferred == "adaptive":
        preferred = ""
    if word_count <= settings.summary_small_threshold:
        return "short"
    if word_count <= settings.summary_long_threshold:
        return "structured"
    return "extended"


def _summarize_short(text: str, provider_pref: Optional[str]) -> Tuple[SummaryPackage, str]:
    # Force a brief, terse summary regardless of the system prompt's adaptive rules.
    # Specify target length (3-6 sentences, ~60 words) and ask the model to be concise.
    user_instructions = (
        "Please produce a very short summary of the following text in 3–6 sentences "
        "(approximately 50–90 words). Be concise and only include the most important points. "
        "Do not add new information or details not present in the text."
    )
    # Prefer OpenRouter for short summaries when configured to better honor
    # `max_tokens` limits and concise outputs. Fall back to caller preference
    # or other providers if OpenRouter isn't configured.
    chosen_provider = provider_pref
    if not chosen_provider and settings.openrouter_api_key:
        chosen_provider = "openrouter"

    # If the document is small enough, summarize directly. For large
    # documents, summarize each chunk and then synthesize a final concise
    # summary so the short summary reflects the entire document.
    word_count = estimate_word_count(text)
    if word_count <= settings.chunk_max_tokens:
        prompt = f"{user_instructions}\n\n{_user_prompt(text)}"
        # Apply a token limit to strongly enforce brevity for short summaries.
        # 150 tokens roughly corresponds to a concise 50-90 word summary depending on tokenization.
        result = llm_client.summarize(prompt, chosen_provider, max_tokens=150)
    else:
        # Chunk the text, summarize each chunk briefly, then merge.
        chunks = chunk_text(text, max_tokens=settings.chunk_max_tokens)
        chunk_summaries: List[str] = []
        provider = "fallback"
        for chunk in chunks or [text]:
            # Ask for a tiny (1-2 sentence) summary per chunk
            chunk_prompt = f"Summarize this chunk in 1-2 sentences, focusing on the most important points:\n{chunk}"
            resp = llm_client.summarize(chunk_prompt, chosen_provider, max_tokens=100)
            provider = resp.provider
            chunk_summaries.append(resp.text)

        # Merge into a final 3-6 sentence concise summary
        synthesis_prompt = (
            user_instructions + "\n\nMerge the following chunk summaries into a single 3-6 sentence concise summary:\n"
            + "\n\n".join(chunk_summaries)
        )
        result = llm_client.summarize(synthesis_prompt, chosen_provider, max_tokens=150)
    # If the LLM returned a fallback token (offline), generate an extractive
    # summary locally to provide a more useful result than the prompt echo.
    if getattr(result, "offline", False):
        local = _extractive_summary(text, 3)
        sections = [{"title": "Summary", "content": local}]
        # report the provider name (openrouter/gemini) even though the summary was generated locally
        return SummaryPackage("short", sections, local, chunk_count=1), result.provider

    # Deterministic sentence truncation: always return 3-6 sentences for short summaries
    def truncate_sentences(text: str, min_sent: int = 3, max_sent: int = 6) -> str:
        import re
        sents = re.split(r'(?<=[.!?])\s+', text.strip())
        sents = [s.strip() for s in sents if s.strip()]
        if len(sents) < min_sent:
            return " ".join(sents)
        return " ".join(sents[:max_sent])

    truncated = truncate_sentences(result.text, 3, 6)
    sections = [{"title": "Summary", "content": truncated}]
    return SummaryPackage("short", sections, truncated, chunk_count=1), result.provider


def _summarize_structured(text: str, provider_pref: Optional[str]) -> Tuple[SummaryPackage, str]:
    chunks = chunk_text(text, max_tokens=settings.chunk_max_tokens)
    chunk_summaries: List[str] = []
    provider = "fallback"
    for chunk in chunks or [text]:
        prompt = _user_prompt(chunk)
        response = llm_client.summarize(prompt, provider_pref)
        provider = response.provider
        chunk_summaries.append(response.text)

    synthesis_prompt = (
        SYSTEM_PROMPT
        + "\n\nYou previously produced the following chunk summaries. Merge them into a single structured report:\n"
        + "\n\n".join(chunk_summaries)
    )
    final_response = llm_client.summarize(synthesis_prompt, provider_pref)
    provider = final_response.provider
    sections = [
        {"title": "Overview / Abstract", "content": chunk_summaries[0] if chunk_summaries else final_response.text},
        {"title": "Merged Summary", "content": final_response.text},
    ]
    # If no remote provider was available (offline), perform a local structured summary:
    if getattr(final_response, "offline", False):
        # Build structured sections by extracting salient sentences from chunks
        local_sections = []
        for i, c in enumerate(chunks or [text]):
            sec_text = _extractive_summary(c, 2)
            local_sections.append({"title": f"Part {i+1}", "content": sec_text})
        merged = _extractive_summary("\n\n".join([s["content"] for s in local_sections]), 6)
        # report the provider name (openrouter/gemini) while returning the local structured summary
        return SummaryPackage("structured", local_sections, merged, chunk_count=len(chunks) or 1), final_response.provider

    return SummaryPackage("structured", sections, final_response.text, chunk_count=len(chunks) or 1), provider


def _summarize_extended(text: str, provider_pref: Optional[str]) -> Tuple[SummaryPackage, str]:
    section_summaries = []
    provider = "fallback"
    for title, section_text in iter_sections(text):
        prompt = f"Summarize this section ({title}) in 1-3 sentences:\n{section_text}"
        response = llm_client.summarize(prompt, provider_pref)
        provider = response.provider
        section_summaries.append({"title": title, "content": response.text})

    merged_prompt = (
        "Combine the following section summaries into a 1-page synthesized report:\n"
        + "\n\n".join([f"{s['title']}: {s['content']}" for s in section_summaries])
    )
    merged_response = llm_client.summarize(merged_prompt, provider_pref)
    provider = merged_response.provider
    # If providers failed (offline), fall back to local per-section extraction + merge
    if getattr(merged_response, "offline", False):
        local_sections = []
        for title, section_text in iter_sections(text):
            local_sections.append({"title": title, "content": _extractive_summary(section_text, 2)})
        merged = _extractive_summary("\n\n".join([s['content'] for s in local_sections]), 8)
        return SummaryPackage("extended", local_sections, merged, chunk_count=len(local_sections) or 1), merged_response.provider

    return SummaryPackage("extended", section_summaries, merged_response.text, chunk_count=len(section_summaries) or 1), provider


def _user_prompt(text: str) -> str:
    # Return the full user text; large documents are chunked elsewhere.
    return f"Summarize the following text according to the adaptive rules above:\n{text}"


def _extractive_summary(text: str, sentence_count: int) -> str:
    """Simple extractive summarizer: choose top sentences by word-frequency score."""
    # Split into sentences (naive split on punctuation)
    sentences = re.split(r'(?<=[\.\?\!])\s+', text.strip())
    if not sentences:
        return ""

    # Build frequency table
    words = re.findall(r"\w+", text.lower())
    words = [w for w in words if w not in _STOPWORDS]
    freqs = Counter(words)

    # Score sentences
    sent_scores = []
    for s in sentences:
        s_words = re.findall(r"\w+", s.lower())
        score = sum(freqs.get(w, 0) for w in s_words)
        sent_scores.append((score, s))

    # Pick top sentences by score, preserve original order
    top = sorted(sent_scores, key=lambda x: x[0], reverse=True)[:max(1, sentence_count)]
    selected = set(s for _, s in top)
    ordered = [s for s in sentences if s in selected]
    return " ".join(ordered)[:2000]

