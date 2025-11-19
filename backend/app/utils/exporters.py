from __future__ import annotations

from pathlib import Path
from typing import Dict

from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from ..config import get_settings


settings = get_settings()


def export_summary(job_id: str, summary: Dict[str, object], fmt: str) -> Path:
    job_dir = settings.storage_jobs_path / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    if fmt == "txt":
        return _export_txt(job_dir, summary)
    if fmt == "pdf":
        return _export_pdf(job_dir, summary)
    if fmt == "docx":
        return _export_docx(job_dir, summary)

    raise ValueError(f"Unsupported format: {fmt}")


def _summary_string(summary: Dict[str, object]) -> str:
    lines = [f"Strategy: {summary.get('strategy')}"]
    for section in summary.get("sections", []):
        lines.append(f"{section.get('title')}\n{section.get('content')}")
    lines.append("Final Synthesis:\n" + summary.get("synthesized", ""))
    return "\n\n".join(lines)


def _export_txt(job_dir: Path, summary: Dict[str, object]) -> Path:
    output = job_dir / "summary.txt"
    output.write_text(_summary_string(summary), encoding="utf-8")
    return output


def _export_pdf(job_dir: Path, summary: Dict[str, object]) -> Path:
    output = job_dir / "summary.pdf"
    c = canvas.Canvas(str(output), pagesize=letter)
    width, height = letter
    text_object = c.beginText(40, height - 40)
    text_object.setFont("Helvetica", 10)
    for line in _summary_string(summary).splitlines():
        text_object.textLine(line)
        if text_object.getY() < 40:
            c.drawText(text_object)
            c.showPage()
            text_object = c.beginText(40, height - 40)
            text_object.setFont("Helvetica", 10)
    c.drawText(text_object)
    c.showPage()
    c.save()
    return output


def _export_docx(job_dir: Path, summary: Dict[str, object]) -> Path:
    output = job_dir / "summary.docx"
    doc = Document()
    doc.add_heading("DocSummarize Report", level=1)
    doc.add_paragraph(f"Strategy: {summary.get('strategy')}")
    for section in summary.get("sections", []):
        doc.add_heading(section.get("title"), level=2)
        doc.add_paragraph(section.get("content"))
    doc.add_heading("Final Synthesis", level=2)
    doc.add_paragraph(summary.get("synthesized", ""))
    doc.save(output)
    return output

