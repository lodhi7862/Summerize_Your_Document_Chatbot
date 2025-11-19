from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

import fitz
import pdfplumber
import pytesseract
from PIL import Image
from docx import Document

logger = logging.getLogger(__name__)


@dataclass
class TextExtractionResult:
    text: str
    word_count: int
    page_count: Optional[int] = None
    metadata: Dict[str, int] | None = None

    @property
    def is_empty(self) -> bool:
        return self.word_count == 0


def extract_text(file_path: Path) -> TextExtractionResult:
    """
    Extract text from a file based on its extension.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    if file_path.stat().st_size == 0:
        logger.warning("File is empty: %s", file_path)
        return TextExtractionResult(
            text="",
            word_count=0,
            metadata={"type": "empty", "error": "File is empty"},
        )
    
    suffix = file_path.suffix.lower()
    logger.info("Extracting text from %s file: %s", suffix or "unknown", file_path.name)
    
    try:
        if suffix == ".pdf":
            return _extract_pdf(file_path)
        if suffix in {".txt", ".md"}:
            return _extract_txt(file_path)
        if suffix in {".docx"}:
            return _extract_docx(file_path)
        if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
            return _extract_image(file_path)

        # default fallback: treat as text
        logger.warning("Unknown file extension %s, treating as text", suffix)
        return _extract_txt(file_path)
    except Exception as e:
        logger.error("Failed to extract text from %s: %s", file_path, e, exc_info=True)
        raise


def _extract_pdf(file_path: Path) -> TextExtractionResult:
    """
    Extract text from PDF using pdfplumber first, fallback to PyMuPDF if pdfplumber fails.
    """
    raw_text = ""
    page_count = 0
    pdfplumber_success = False
    
    # Try pdfplumber first (better for text-based PDFs)
    try:
        words = []
        with pdfplumber.open(file_path) as pdf:
            page_count = len(pdf.pages)
            for page in pdf.pages:
                try:
                    content = page.extract_text() or ""
                    words.append(content)
                except Exception as e:
                    # Skip problematic pages
                    logger.warning("pdfplumber failed on page %d: %s", page.page_number, e)
                    words.append("")
        raw_text = "\n".join(words).strip()
        word_count = len(raw_text.split())
        if word_count > 0:
            pdfplumber_success = True
            logger.info("Extracted %d words from PDF using pdfplumber", word_count)
        else:
            logger.warning("pdfplumber extracted 0 words, falling back to PyMuPDF")
    except Exception as e:
        # pdfplumber completely failed to open
        logger.warning("pdfplumber failed to open PDF, trying PyMuPDF: %s", e)
    
    # If pdfplumber failed or extracted nothing, try PyMuPDF
    if not pdfplumber_success:
        try:
            doc = fitz.open(file_path)
            page_count = len(doc)
            text_chunks = []
            for page_num in range(page_count):
                try:
                    page = doc[page_num]
                    text_chunks.append(page.get_text())
                except Exception as page_err:
                    logger.warning("PyMuPDF failed on page %d: %s", page_num, page_err)
                    text_chunks.append("")
            raw_text = "\n".join(text_chunks).strip()
            doc.close()
            word_count = len(raw_text.split())
            if word_count > 0:
                logger.info("Extracted %d words from PDF using PyMuPDF", word_count)
            else:
                logger.warning("PyMuPDF extracted 0 words")
        except Exception as e2:
            # PyMuPDF also failed
            logger.error("PyMuPDF extraction failed: %s", e2)
            raw_text = ""

    word_count = len(raw_text.split())
    
    # If we got very little text, try OCR as fallback (might be scanned PDF)
    # Only if Tesseract is available
    if word_count < 50:
        try:
            # Check if Tesseract is available
            pytesseract.get_tesseract_version()
            logger.info("Low word count (%d), attempting OCR fallback", word_count)
            try:
                ocr_text = _ocr_pdf(file_path)
                ocr_word_count = len(ocr_text.split())
                if ocr_word_count > word_count:
                    logger.info("OCR extracted %d words vs %d from text extraction", ocr_word_count, word_count)
                    raw_text = ocr_text
                    word_count = ocr_word_count
                else:
                    logger.info("OCR did not improve extraction (%d words)", ocr_word_count)
            except Exception as e:
                logger.warning("OCR fallback failed: %s", e)
                # Continue with what we have
        except Exception:
            # Tesseract not available, skip OCR
            logger.debug("Tesseract not available, skipping OCR fallback")
    
    # Final check - if still empty, log warning
    if word_count == 0:
        logger.warning("PDF extraction returned 0 words after all methods. File: %s", file_path)

    # Determine which method was used
    extraction_method = "failed"
    if word_count > 0:
        if pdfplumber_success:
            extraction_method = "pdfplumber"
        else:
            extraction_method = "pymupdf"

    return TextExtractionResult(
        text=raw_text,
        word_count=word_count,
        page_count=page_count,
        metadata={"type": "pdf", "extraction_method": extraction_method},
    )


def _extract_docx(file_path: Path) -> TextExtractionResult:
    doc = Document(file_path)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    raw_text = "\n".join(paragraphs)
    return TextExtractionResult(
        text=raw_text,
        word_count=len(raw_text.split()),
        metadata={"type": "docx"},
    )


def _extract_txt(file_path: Path) -> TextExtractionResult:
    raw_text = file_path.read_text(encoding="utf-8", errors="ignore")
    return TextExtractionResult(
        text=raw_text,
        word_count=len(raw_text.split()),
        metadata={"type": "text"},
    )


def _extract_image(file_path: Path) -> TextExtractionResult:
    image = Image.open(file_path)
    raw_text = pytesseract.image_to_string(image)
    return TextExtractionResult(
        text=raw_text,
        word_count=len(raw_text.split()),
        metadata={"type": "image"},
    )


def _ocr_pdf(file_path: Path) -> str:
    """
    Perform OCR on PDF pages using Tesseract.
    """
    text_chunks = []
    doc = None
    try:
        doc = fitz.open(file_path)
        for page_num, page in enumerate(doc):
            try:
                pix = page.get_pixmap(dpi=200)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = pytesseract.image_to_string(image)
                text_chunks.append(ocr_text)
            except Exception as e:
                logger.warning("OCR failed for page %d: %s", page_num, e)
                text_chunks.append("")
    except Exception as e:
        logger.error("Failed to open PDF for OCR: %s", e)
        return ""
    finally:
        if doc:
            doc.close()
    return "\n".join(text_chunks)

