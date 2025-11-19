import os
import sys

os.environ.setdefault("STORAGE_ROOT", "test_storage")
os.environ.setdefault("CELERY_ALWAYS_EAGER", "1")

sys.path.append("backend")

from app.summarization.chunker import chunk_text, iter_sections
from app.summarization.service import summarize_text


def test_chunk_text_overlap():
    text = " ".join([f"word{i}" for i in range(1000)])
    chunks = chunk_text(text, max_tokens=200, overlap_ratio=0.1)
    assert len(chunks) > 1
    assert "word0" in chunks[0]


def test_summarize_text_returns_sections():
    text = "DocSummarize " * 200
    summary = summarize_text(text, metadata={"type": "text"})
    assert "sections" in summary
    assert summary["sections"]
    assert summary["chunk_count"] >= 1


def test_iter_sections_parses_headings():
    text = "INTRODUCTION:\nThis introduces.\nMETHODOLOGY:\nSteps here."
    sections = list(iter_sections(text))
    assert len(sections) >= 2
    titles = {title for title, _ in sections}
    assert "Introduction" in titles

