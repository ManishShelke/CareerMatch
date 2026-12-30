"""Resume extraction, skill parsing, and file validation tests."""

from __future__ import annotations

from app.services.resume_parser.extractor import extract_text_from_docx, extract_text_from_pdf
from app.services.resume_parser.parser import parse_resume_rule_based
from tests.conftest import SAMPLE_RESUME_LINES, make_synthetic_docx, make_synthetic_pdf


def test_docx_extraction_and_parsing():
    raw = make_synthetic_docx(SAMPLE_RESUME_LINES)
    text, warnings = extract_text_from_docx(raw)
    assert "Aarav Sharma" in text
    assert not warnings

    structured, method = parse_resume_rule_based(text)
    assert structured["full_name"] == "Aarav Sharma"
    assert structured["email"] == "aarav.sharma@example.com"
    assert "linkedin.com/in/aarav-sharma" in (structured["linkedin_url"] or "")
    assert "github.com/aaravsharma" in (structured["github_url"] or "")
    assert "Bengaluru" in (structured["location"] or "")
    assert structured["experience_years"] >= 1.5
    skill_names = {s["name"] for s in structured["skills"]}
    assert {"Python", "FastAPI", "React", "Next.js", "PostgreSQL", "Docker"}.issubset(skill_names)
    assert "Communication" in skill_names
    assert len(structured["education"]) >= 1
    assert len(structured["experience"]) >= 1
    assert len(structured["projects"]) >= 1
    assert method in ("rule_based_nlp", "spacy_hybrid")


def test_pdf_extraction_and_no_hallucinations():
    pdf_bytes = make_synthetic_pdf("Ananya Rao\nananya@example.com\nSkills\nPython SQL Git")
    text, warnings = extract_text_from_pdf(pdf_bytes)
    assert "Ananya Rao" in text
    assert not warnings

    structured, _ = parse_resume_rule_based(text)
    assert structured["email"] == "ananya@example.com"
    # Missing fields must remain None/empty, never invented
    assert structured["phone"] is None
    assert structured["linkedin_url"] is None
    assert structured["github_url"] is None
    assert structured["certifications"] == []
    skill_names = {s["name"] for s in structured["skills"]}
    assert {"Python", "SQL", "Git"}.issubset(skill_names)


def test_upload_rejects_bad_extension_and_fake_pdf(client):
    client.post(
        "/api/auth/register",
        json={"email": "u@example.com", "password": "Password123"},
    )
    bad_ext = client.post(
        "/api/resumes/upload",
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    fake_pdf = client.post(
        "/api/resumes/upload",
        files={"file": ("fake.pdf", b"not actually a pdf file", "application/pdf")},
    )
    assert fake_pdf.status_code == 400

    empty_docx = client.post(
        "/api/resumes/upload",
        files={"file": ("empty.docx", b"", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert empty_docx.status_code == 400
