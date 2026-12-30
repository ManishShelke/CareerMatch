"""Job normalization, deduplication, and freshness maintenance tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.database.session import get_session_factory
from app.models.models import Job
from app.services.job_discovery.service import update_job_freshness, upsert_normalized_jobs
from app.services.job_normalizer.normalizer import normalize_job_posting
from app.services.scrapers.base import RawJobPosting


def test_normalization_and_skill_split():
    raw = RawJobPosting(
        external_id="1",
        title="Software Engineer (Backend)",
        company="FinPay Pvt Ltd",
        location="Bengaluru, India",
        description=(
            "Requirements:\n"
            "- 1-3 years of experience building APIs with Python, FastAPI, and PostgreSQL.\n"
            "- Bachelor's degree in Computer Science.\n"
            "Salary: INR 12 LPA - 18 LPA\n"
            "Preferred:\n"
            "- Nice to have: Kubernetes and Apache Kafka."
        ),
        source_platform="greenhouse",
        source_url="https://example.com/jobs/1",
        apply_url="https://example.com/jobs/1/apply",
    )
    norm = normalize_job_posting(raw)
    assert norm["experience_min"] == 1.0
    assert norm["experience_max"] == 3.0
    assert norm["salary_currency"] == "INR"
    assert norm["salary_min"] == 1_200_000.0
    assert norm["salary_max"] == 1_800_000.0
    assert norm["country"] == "India"
    assert {"Python", "FastAPI", "PostgreSQL"}.issubset(set(norm["required_skills"]))
    assert "Kubernetes" in norm["preferred_skills"]
    assert "Kubernetes" not in norm["required_skills"]


def test_deduplication_and_freshness():
    db = get_session_factory()()
    try:
        j1 = RawJobPosting(
            external_id="1",
            title="Frontend Engineer",
            company="Alpha Labs",
            location="Remote",
            description="React and TypeScript role.",
            source_platform="lever",
            source_url="https://example.com/1",
            apply_url="https://example.com/1",
        )
        j1_dup = RawJobPosting(
            external_id="1b",
            title="Frontend Engineer",
            company="Alpha Labs Inc.",
            location="Remote",
            description="Duplicate posting from another feed.",
            source_platform="greenhouse",
            source_url="https://example.com/1b",
            apply_url="https://example.com/1b",
        )
        created, updated, dups = upsert_normalized_jobs(db, [j1, j1_dup])
        assert created == 1
        assert updated == 0
        assert dups == 1

        # Running again updates existing record rather than inserting duplicate
        created2, updated2, _ = upsert_normalized_jobs(db, [j1])
        assert created2 == 0
        assert updated2 == 1
        assert db.query(Job).count() == 1

        # Mark listing old to test stale detection
        job = db.query(Job).first()
        job.last_verified_at = datetime.now(timezone.utc) - timedelta(days=20)
        db.commit()
        stats = update_job_freshness(db)
        assert stats["marked_stale"] == 1
        db.refresh(job)
        assert job.status == "stale"
    finally:
        db.close()
