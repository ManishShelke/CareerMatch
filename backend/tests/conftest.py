"""Pytest fixtures: isolated temporary SQLite DB, TestClient, and synthetic resume builders."""

from __future__ import annotations

import io
import os
import tempfile
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.database.base import Base
from app.database.session import reset_engine
from app.models import models  # noqa: F401


@pytest.fixture(autouse=True)
def isolated_env(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_careermatch.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-for-automated-tests-only-1234567890")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv("LLM_PROVIDER", "none")
    monkeypatch.setenv("SEARCH_PROVIDER", "none")
    monkeypatch.setenv("USE_LOCAL_EMBEDDINGS", "false")
    monkeypatch.setenv("ENABLE_BACKGROUND_REFRESH", "false")

    get_settings.cache_clear()
    rate_limiter.reset()
    engine = reset_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()
    get_settings.cache_clear()


@pytest.fixture
def client():
    from app.main import app

    with TestClient(app) as tc:
        yield tc


def make_synthetic_docx(text_lines: list[str]) -> bytes:
    """Create a valid in-memory DOCX document for testing."""
    doc = Document()
    for line in text_lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_synthetic_pdf(text: str) -> bytes:
    """Create a minimal standards-compliant PDF containing selectable text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    lines = escaped.splitlines()
    stream_cmds = ["BT", "/F1 11 Tf", "50 750 Td", "14 TL"]
    for line in lines:
        stream_cmds.append(f"({line}) Tj T*")
    stream_cmds.append("ET")
    stream = "\n".join(stream_cmds).encode("latin-1", errors="replace")

    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /MediaBox [0 0 612 792] /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        f"5 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(out.tell())
        out.write(obj)
    xref_pos = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    out.write(b"0000000000 65535 f \n")
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode("ascii"))
    out.write(
        f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return out.getvalue()


SAMPLE_RESUME_LINES = [
    "Aarav Sharma",
    "Bengaluru, India | aarav.sharma@example.com | +91 9876543210",
    "https://linkedin.com/in/aarav-sharma | https://github.com/aaravsharma",
    "Summary",
    "Full-stack software engineer with 2 years of experience building Python FastAPI and React Next.js web applications.",
    "Skills",
    "Python, TypeScript, JavaScript, React, Next.js, FastAPI, PostgreSQL, Docker, Git, REST APIs, scikit-learn, Tailwind CSS, Communication, Problem Solving",
    "Experience",
    "Software Engineer | Acme Cloud Labs | 2024 - Present",
    "- Built REST APIs with FastAPI and PostgreSQL reducing p95 latency by 38% across 50000 users.",
    "- Deployed containerized microservices with Docker and GitHub Actions CI/CD.",
    "Projects",
    "Resume Screener | Python, FastAPI, React",
    "- Developed an NLP document parser and web dashboard with 92% extraction recall.",
    "Education",
    "B.Tech in Computer Science and Engineering | RV College of Engineering | 2020 - 2024 | CGPA: 8.6/10",
    "Certifications",
    "AWS Cloud Practitioner",
]
