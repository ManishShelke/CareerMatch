"""End-to-end backend workflow test covering all 10 required user journeys."""

from __future__ import annotations

from app.database.session import get_session_factory
from app.services.job_discovery.service import upsert_normalized_jobs
from app.services.scrapers.base import RawJobPosting
from tests.conftest import SAMPLE_RESUME_LINES, make_synthetic_docx


def test_full_end_to_end_journey(client):
    # 1. Register user
    reg = client.post(
        "/api/auth/register",
        json={"email": "aarav@example.com", "password": "Password123", "full_name": "Aarav Sharma"},
    )
    assert reg.status_code == 201

    # 2. Upload synthetic resume (DOCX)
    docx = make_synthetic_docx(SAMPLE_RESUME_LINES)
    up = client.post(
        "/api/resumes/upload",
        files={"file": ("aarav_resume.docx", docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up.status_code == 201, up.text
    resume = up.json()
    resume_id = resume["id"]
    assert resume["latest_analysis"] is not None
    assert resume["latest_analysis"]["overall_score"] > 50

    # 3. Verify extracted profile
    profile = client.get("/api/profile").json()
    assert profile["name"] == "Aarav Sharma"
    assert len(profile["skills"]) >= 6

    # 4. Edit and confirm skills + preferences
    updated_skills = profile["skills"] + [{"name": "Kubernetes", "category": "Cloud & DevOps", "source": "user_confirmed"}]
    patch = client.patch(
        f"/api/resumes/{resume_id}/profile",
        json={
            "skills": updated_skills,
            "profile_confirmed": True,
            "career_preferences": {
                "target_roles": ["Full Stack Engineer", "Backend Engineer"],
                "preferred_locations": ["Bengaluru", "India"],
                "workplace_types": ["Hybrid", "Remote"],
                "employment_types": ["Full-time"],
                "open_to_relocation": True,
                "is_fresher": False,
            },
        },
    )
    assert patch.status_code == 200
    assert patch.json()["profile_confirmed"] is True

    # 5. Ingest real-schema job postings (simulating verified adapter output without network in CI)
    db = get_session_factory()()
    try:
        upsert_normalized_jobs(
            db,
            [
                RawJobPosting(
                    external_id="gh-101",
                    title="Full Stack Engineer",
                    company="CloudBench",
                    location="Bengaluru, India",
                    description="1-3 years experience with Python, FastAPI, React, TypeScript, PostgreSQL, Docker, Kubernetes. Salary INR 14 LPA - 22 LPA.",
                    source_platform="greenhouse",
                    source_url="https://boards.greenhouse.io/cloudbench/jobs/101",
                    apply_url="https://boards.greenhouse.io/cloudbench/jobs/101",
                    workplace_type="Hybrid",
                ),
                RawJobPosting(
                    external_id="lv-102",
                    title="Backend Engineer - Python",
                    company="FinEdge",
                    location="Remote, India",
                    description="Build REST APIs with Python, FastAPI, PostgreSQL, Redis. Nice to have: AWS and Terraform.",
                    source_platform="lever",
                    source_url="https://jobs.lever.co/finedge/102",
                    apply_url="https://jobs.lever.co/finedge/102/apply",
                    workplace_type="Remote",
                ),
            ],
        )
    finally:
        db.close()

    # Search jobs
    search = client.post("/api/jobs/search", json={"location": "Bengaluru"})
    assert search.status_code == 200
    assert search.json()["total"] == 1
    first_job_id = search.json()["items"][0]["id"]

    # 6. Run matching engine
    gen = client.post("/api/matches/generate", json={"force_refresh": True})
    assert gen.status_code == 200
    assert gen.json()["matches_computed"] == 2

    # 7 & 8. Best career match + Top 5
    best = client.get("/api/matches/best").json()
    assert best["has_suitable_match"] is True
    assert best["best_match"] is not None
    assert len(best["top_five"]) == 2
    assert best["best_match"]["job"]["company"] == "CloudBench"

    # Compare jobs
    all_jobs = client.get("/api/jobs").json()["items"]
    comp = client.post("/api/matches/compare", json={"job_ids": [j["id"] for j in all_jobs]})
    assert comp.status_code == 200
    assert "Python" in comp.json()["shared_matched_skills"]

    # 9. Save a job
    saved = client.post("/api/saved-jobs", json={"job_id": first_job_id, "notes": "Strong match"})
    assert saved.status_code == 201
    saved_list = client.get("/api/saved-jobs").json()
    assert len(saved_list) == 1

    # 10. Generate gap analysis and 30/60/90 roadmap
    gap = client.post("/api/career/gap-analysis", json={"target_role": "Backend Engineer"})
    assert gap.status_code == 200
    assert "Python" in gap.json()["existing_skills"]

    roadmap = client.post("/api/career/roadmap", json={"target_role": "Backend Engineer", "hours_per_week": 12})
    assert roadmap.status_code == 200
    assert len(roadmap.json()["phases"]) == 3
    assert len(client.get("/api/career/roadmap").json()) == 1

    # Dashboard overview reflects all live state
    overview = client.get("/api/dashboard/overview").json()
    assert overview["has_resume"] is True
    assert overview["saved_jobs_count"] == 1
    assert overview["active_jobs_count"] == 2
    assert overview["best_match"] is not None
