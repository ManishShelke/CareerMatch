"""Document text extraction for PDF (PyMuPDF/pypdf) and DOCX (python-docx)."""

from __future__ import annotations

import io
import logging
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from app.utils.text import clean_text

logger = logging.getLogger(__name__)


def extract_text_from_pdf(content: bytes) -> tuple[str, list[str]]:
    warnings: list[str] = []
    text_parts: list[str] = []

    # Try PyMuPDF first when installed (better layout preservation)
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=content, filetype="pdf")
        try:
            for page in doc:
                text_parts.append(page.get_text("text"))
        finally:
            doc.close()
        combined = clean_text("\n\n".join(text_parts))
        if combined:
            return combined, warnings
    except ImportError:
        pass
    except Exception as exc:
        logger.debug("PyMuPDF extraction failed, trying pypdf: %s", exc)
        warnings.append("Primary PDF engine failed; fell back to pypdf.")

    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            warnings.append("Uploaded PDF appears to be password-protected or encrypted.")
            return "", warnings
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
        combined = clean_text("\n\n".join(text_parts))
        if not combined:
            warnings.append(
                "No selectable text was found in this PDF. It may be a scanned image; please upload a text-based PDF or DOCX."
            )
        return combined, warnings
    except Exception as exc:
        logger.warning("pypdf extraction failed: %s", exc)
        warnings.append(f"Could not extract text from PDF: {exc}")
        return "", warnings


def extract_text_from_docx(content: bytes) -> tuple[str, list[str]]:
    warnings: list[str] = []
    lines: list[str] = []
    try:
        doc = Document(io.BytesIO(content))
        for para in doc.paragraphs:
            txt = para.text.strip()
            if txt:
                lines.append(txt)
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    lines.append(" | ".join(cells))
        combined = clean_text("\n".join(lines))
        if not combined:
            warnings.append("No readable text was found inside the DOCX file.")
        return combined, warnings
    except Exception as exc:
        logger.warning("DOCX extraction failed: %s", exc)
        warnings.append(f"Could not extract text from DOCX: {exc}")
        return "", warnings


def extract_resume_text(file_path: str | Path, content: bytes | None = None) -> tuple[str, list[str]]:
    path = Path(file_path)
    raw = content if content is not None else path.read_bytes()
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(raw)
    if ext == ".docx":
        return extract_text_from_docx(raw)
    return "", [f"Unsupported file extension '{ext}'."]
