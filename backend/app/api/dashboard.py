"""Aggregated dashboard overview API endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_or_create_profile
from app.api.matches import _saved_ids_for, _serialize_match
from app.api.resumes import _analysis_to_schema
from app.core.config import get_settings
from app.database.session import get_db
from app.models.models import (
    CareerRoadmap,
    Job,
    JobMatch,
    JobSourceRun,
    Resume,
    SavedJob,
    User,
)
from app.schemas.job import JobSourceRunResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def get_dashboard_overview(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    profile = get_or_create_profile(db, user)

    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(desc(Resume.uploaded_at))
        .first()
    )
    latest_analysis = latest_resume.analyses[-1] if (latest_resume and latest_resume.analyses) else None

    active_jobs_count = db.query(Job).filter(Job.status == "active").count()
    saved_count = db.query(SavedJob).filter(SavedJob.candidate_id == profile.id).count()
    matches_count = db.query(JobMatch).filter(JobMatch.candidate_id == profile.id).count()

    top_matches = (
        db.query(JobMatch)
        .join(Job, Job.id == JobMatch.job_id)
        .filter(JobMatch.candidate_id == profile.id, Job.status.in_(["active", "stale"]))
        .order_by(desc(JobMatch.match_score))
        .limit(5)
        .all()
    )
    saved_ids = _saved_ids_for(db, profile.id)
    serialized_matches = [_serialize_match(m, saved_ids) for m in top_matches]

    best_match = (
        serialized_matches[0]
        if serialized_matches and serialized_matches[0].match_score >= settings.best_match_min_score
        else None
    )

    missing_skills_freq: dict[str, int] = {}
    for m in top_matches:
        for sk in m.missing_skills or []:
            missing_skills_freq[sk] = missing_skills_freq.get(sk, 0) + 1
    top_missing = [k for k, _ in sorted(missing_skills_freq.items(), key=lambda x: x[1], reverse=True)[:8]]

    latest_roadmap = (
        db.query(CareerRoadmap)
        .filter(CareerRoadmap.candidate_id == profile.id)
        .order_by(desc(CareerRoadmap.generated_at))
        .first()
    )
    recent_runs = (
        db.query(JobSourceRun)
        .order_by(desc(JobSourceRun.started_at))
        .limit(6)
        .all()
    )

    return {
        "candidate_name": profile.name or user.email.split("@")[0],
        "profile_confirmed": profile.profile_confirmed,
        "location": profile.location,
        "skills_count": len(profile.skills),
        "has_resume": latest_resume is not None,
        "latest_resume_id": latest_resume.id if latest_resume else None,
        "latest_resume_filename": latest_resume.original_filename if latest_resume else None,
        "resume_score": latest_analysis.overall_score if latest_analysis else None,
        "latest_analysis": _analysis_to_schema(latest_analysis),
        "active_jobs_count": active_jobs_count,
        "matched_jobs_count": matches_count,
        "saved_jobs_count": saved_count,
        "best_match": best_match,
        "recent_matches": serialized_matches,
        "top_missing_skills": top_missing,
        "latest_roadmap": (
            {
                "id": latest_roadmap.id,
                "target_role": latest_roadmap.target_role,
                "generated_at": latest_roadmap.generated_at,
                "phases_count": len((latest_roadmap.roadmap_data or {}).get("phases") or []),
                "suggested_target_skills": (latest_roadmap.roadmap_data or {}).get("suggested_target_skills") or [],
            }
            if latest_roadmap
            else None
        ),
        "recent_discovery_runs": [JobSourceRunResponse.model_validate(r) for r in recent_runs],
        "integrations": {
            "llm_configured": settings.is_llm_configured,
            "llm_provider": settings.llm_provider if settings.is_llm_configured else "fallback_nlp",
            "search_configured": settings.is_search_configured,
            "search_provider": settings.search_provider if settings.is_search_configured else "ats_direct",
            "playwright_enabled": settings.playwright_enabled,
        },
    }
