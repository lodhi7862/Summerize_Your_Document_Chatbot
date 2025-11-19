from __future__ import annotations

from typing import Iterable, List


def chunk_text(
    text: str,
    max_tokens: int = 1800,
    overlap_ratio: float = 0.05,
) -> List[str]:
    """
    Split text into overlapping chunks using word boundaries.
    """

    words = text.split()
    if not words:
        return []

    max_tokens = max(200, max_tokens)
    overlap = int(max_tokens * overlap_ratio)
    start = 0
    chunks: List[str] = []

    while start < len(words):
        end = min(start + max_tokens, len(words))
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        if end == len(words):
            break
        start = end - overlap
        if start < 0:
            start = 0

    return chunks


def estimate_word_count(text: str) -> int:
    return len(text.split())


def iter_sections(text: str) -> Iterable[tuple[str, str]]:
    """
    Yield section title + content pairs by looking for heading-like markers.
    """

    current_title = "Section"
    buffer: List[str] = []

    def flush_buffer():
        nonlocal buffer, current_title
        if buffer:
            yield current_title, "\n".join(buffer).strip()
            buffer = []

    for paragraph in text.split("\n"):
        stripped = paragraph.strip()
        if not stripped:
            continue
        if stripped.isupper() or stripped.endswith(":"):
            yield from flush_buffer()
            current_title = stripped.strip(":").title()
            continue
        buffer.append(stripped)

    yield from flush_buffer()

