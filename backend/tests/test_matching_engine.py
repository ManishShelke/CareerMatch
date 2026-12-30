"""Explainable job matching engine tests including threshold honesty and fairness."""

from __future__ import annotations

from app.services.matching_engine.matcher import compute_matches_for_candidate


def test_matching_ranks_relevant_job_higher():
    candidate = {
        "location": "Bengaluru, India",
        "summary": "Python FastAPI PostgreSQL backend engineer with React experience.",
        "experience_years": 2.0,
        "experience": [{"title": "Backend Engineer", "description": "Built FastAPI services", "highlights": []}],
        "internships": [],
        "education": [{"degree": "B.Tech in Computer Science"}],
        "projects": [],
        "career_preferences": {
            "target_roles": ["Backend Engineer"],
            "preferred_locations": ["Bengaluru", "India"],
            "workplace_types": ["Hybrid", "Remote"],
            "employment_types": ["Full-time"],
        },
        "skills": [
            {"name": "Python", "category": "Programming Languages"},
            {"name": "FastAPI", "category": "Frameworks"},
            {"name": "PostgreSQL", "category": "Databases"},
            {"name": "Docker", "category": "Cloud & DevOps"},
        ],
    }

    strong_job = {
        "id": 1,
        "title": "Backend Engineer (Python/FastAPI)",
        "company": "GoodFit Corp",
        "description": "Build scalable Python FastAPI microservices backed by PostgreSQL and Docker.",
        "location": "Bengaluru, India",
        "country": "India",
        "experience_min": 1.0,
        "experience_max": 3.0,
        "employment_type": "Full-time",
        "workplace_type": "Hybrid",
        "education_requirement": "B.Tech",
        "department": "Engineering",
        "verification_status": "verified",
        "required_skills": ["Python", "FastAPI", "PostgreSQL"],
        "preferred_skills": ["Docker"],
    }

    weak_job = {
        "id": 2,
        "title": "Senior iOS Swift Architect",
        "company": "Mismatch Inc",
        "description": "10+ years Swift, Objective-C, Metal graphics shaders, iOS platform architecture.",
        "location": "Berlin, Germany",
        "country": "Germany",
        "experience_min": 8.0,
        "experience_max": 12.0,
        "employment_type": "Full-time",
        "workplace_type": "On-site",
        "education_requirement": "Master's",
        "department": "Mobile",
        "verification_status": "verified",
        "required_skills": ["Swift", "Kubernetes", "Terraform"],
        "preferred_skills": [],
    }

    results, method = compute_matches_for_candidate(candidate, [weak_job, strong_job])
    assert method == "tfidf_cosine"
    assert results[0]["job_id"] == 1
    assert results[0]["match_score"] > results[1]["match_score"] + 35
    assert "Python" in results[0]["matched_skills"]
    assert results[0]["missing_skills"] == []
    assert "Swift" in results[1]["missing_skills"]
    assert "NOT hiring probabilities" in results[0]["explanation"]["disclaimer"]


def test_matching_ignores_protected_attributes():
    base_cand = {
        "location": "Remote",
        "summary": "Python developer.",
        "experience_years": 1.0,
        "experience": [],
        "internships": [],
        "education": [],
        "projects": [],
        "career_preferences": {"preferred_locations": ["Remote"]},
        "skills": [{"name": "Python", "category": "Programming Languages"}],
    }
    with_extra = dict(base_cand)
    with_extra["gender"] = "Other"
    with_extra["age"] = 55
    with_extra["caste"] = "Any"
    with_extra["religion"] = "Any"

    job = {
        "id": 10,
        "title": "Python Developer",
        "company": "FairCo",
        "description": "Python backend APIs",
        "location": "Remote",
        "workplace_type": "Remote",
        "employment_type": "Full-time",
        "required_skills": ["Python"],
        "preferred_skills": [],
    }
    r1, _ = compute_matches_for_candidate(base_cand, [job])
    r2, _ = compute_matches_for_candidate(with_extra, [job])
    assert r1[0]["match_score"] == r2[0]["match_score"]
