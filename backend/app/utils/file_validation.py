"""Secure upload validation: extension, magic-byte MIME verification, size limits, safe filenames."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_MIME_TYPES = {
    ".pdf": {"application/pdf", "application/octet-stream", "application/x-pdf"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
}


def verify_magic_bytes(extension: str, content: bytes) -> str:
    """Inspect file magic header and return canonical MIME type."""
    if extension == ".pdf":
        # PDF files begin with %PDF- (allow brief leading BOM/whitespace within first 16 bytes)
        if b"%PDF-" in content[:1024]:
            return "application/pdf"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file does not appear to be a valid PDF document.",
        )

    if extension == ".docx":
        # DOCX is a ZIP container starting with PK\x03\x04 and containing word/document.xml
        if content[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08") and b"word/" in content[:65536]:
            return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file does not appear to be a valid DOCX document.",
        )

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unsupported file type. Only PDF and DOCX resumes are accepted.",
    )


async def validate_and_save_resume(upload: UploadFile, user_id: int) -> tuple[Path, str, int, bytes]:
    """Validate uploaded resume and save outside public web root using a random UUID filename.

    Returns (saved_path, canonical_mime_type, file_size_bytes, raw_bytes).
    """
    settings = get_settings()
    raw_name = (upload.filename or "resume").replace("\\", "/").split("/")[-1].strip()
    ext = Path(raw_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file extension. Please upload a .pdf or .docx file.",
        )

    declared_mime = (upload.content_type or "application/octet-stream").lower().split(";")[0].strip()
    if declared_mime not in ALLOWED_MIME_TYPES[ext]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File MIME type '{declared_mime}' does not match '{ext}'.",
        )

    # Read up to max_bytes + 1 to enforce limit safely in memory
    max_bytes = settings.max_upload_size_bytes
    content = await upload.read(max_bytes + 1)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    canonical_mime = verify_magic_bytes(ext, content)

    user_dir = (settings.upload_path / f"user_{user_id}").resolve()
    # Path traversal guard
    if settings.upload_path not in user_dir.parents:
        raise HTTPException(status_code=400, detail="Invalid storage path.")
    user_dir.mkdir(parents=True, exist_ok=True)

    safe_filename = f"{uuid.uuid4().hex}{ext}"
    target = (user_dir / safe_filename).resolve()
    if user_dir not in target.parents:
        raise HTTPException(status_code=400, detail="Invalid target path.")

    target.write_bytes(content)
    return target, canonical_mime, len(content), content


def safe_delete_file(file_path: str) -> None:
    """Safely remove a stored resume file if it resides inside upload_dir."""
    settings = get_settings()
    try:
        target = Path(file_path).resolve()
        if settings.upload_path in target.parents and target.is_file():
            target.unlink(missing_ok=True)
    except OSError:
        pass
