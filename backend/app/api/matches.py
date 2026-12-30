"""Recommendations, explainable matching, Best Career Match, and comparison API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_or_create_profile
from app.api.jobs import serialize_job
from app.core.config import get_settings
from app.database.session import get_db
from app.models.models import CandidateProfile, Job, JobMatch, SavedJob, User
from app.schemas.match import (
    BestMatchResponse,
    JobMatchResponse,
    MatchCompareRequest,
    MatchCompareResponse,
    MatchExplanation,
    MatchGenerateRequest,
    MatchGenerateResponse,
    ScoreBreakdown,
)
from app.services.matching_engine.matcher import MATCH_DISCLAIMER, compute_matches_for_candidate

router = APIRouter(prefix="/matches", tags=["Matching & Recommendations"])


def _profile_to_matcher_dict(profile: CandidateProfile) -> dict:
    return {
        "location": profile.location,
        "summary": profile.summary,
        "experience_years": profile.experience_years,
        "experience": profile.experience or [],
        "internships": profile.internships or [],
        "education": profile.education or [],
        "projects": profile.projects or [],
        "career_preferences": profile.career_preferences or {},
        "skills": [
            {"name": cs.skill.name, "category": cs.skill.category}
            for cs in profile.skills
            if cs.skill
        ],
    }


def _job_to_matcher_dict(job: Job) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "description": job.description,
        "location": job.location,
        "country": job.country,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "salary_currency": job.salary_currency,
        "experience_min": job.experience_min,
        "experience_max": job.experience_max,
        "employment_type": job.employment_type,
        "workplace_type": job.workplace_type,
        "education_requirement": job.education_requirement,
        "department": job.department,
        "verification_status": job.verification_status,
        "embedding": job.embedding,
        "required_skills": [js.skill.name for js in job.skills if js.requirement_type == "required" and js.skill],
        "preferred_skills": [js.skill.name for js in job.skills if js.requirement_type == "preferred" and js.skill],
    }


def _serialize_match(match: JobMatch, saved_ids: set[int]) -> JobMatchResponse:
    return JobMatchResponse(
        id=match.id,
        job_id=match.job_id,
        match_score=match.match_score,
        score_breakdown=ScoreBreakdown.model_validate(match.score_breakdown),
        matched_skills=match.matched_skills or [],
        missing_skills=match.missing_skills or [],
        matched_preferred_skills=match.matched_preferred_skills or [],
        explanation=MatchExplanation.model_validate(match.explanation),
        generated_at=match.generated_at,
        job=serialize_job(
            match.job,
            saved_job_ids=saved_ids,
            match_scores={match.job_id: match.match_score},
        ),
    )


def _saved_ids_for(db: Session, profile_id: int) -> set[int]:
    return {r[0] for r in db.query(SavedJob.job_id).filter(SavedJob.candidate_id == profile_id).all()}


@router.post("/generate", response_model=MatchGenerateResponse)
def generate_matches(
    payload: MatchGenerateRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opts = payload or MatchGenerateRequest()
    profile = get_or_create_profile(db, user)

    job_query = db.query(Job)
    if opts.include_stale:
        job_query = job_query.filter(Job.status.in_(["active", "stale"]))
    else:
        job_query = job_query.filter(Job.status == "active")
    jobs = job_query.all()

    if not jobs:
        return MatchGenerateResponse(
            matches_computed=0,
            total_active_jobs=0,
            semantic_method="none",
            top_score=None,
            message="No active job listings found in the database yet. Run Live Job Discovery first.",
        )

    cand_dict = _profile_to_matcher_dict(profile)
    job_dicts = [_job_to_matcher_dict(j) for j in jobs]
    computed, sem_method = compute_matches_for_candidate(cand_dict, job_dicts)

    now = datetime.now(timezone.utc)
    if opts.force_refresh:
        db.query(JobMatch).filter(JobMatch.candidate_id == profile.id).delete()
        db.flush()

    existing_map = {
        jm.job_id: jm
        for jm in db.query(JobMatch).filter(JobMatch.candidate_id == profile.id).all()
    }

    for rec in computed:
        existing = existing_map.get(rec["job_id"])
        if existing:
            existing.match_score = rec["match_score"]
            existing.score_breakdown = rec["score_breakdown"]
            existing.matched_skills = rec["matched_skills"]
            existing.missing_skills = rec["missing_skills"]
            existing.matched_preferred_skills = rec["matched_preferred_skills"]
            existing.explanation = rec["explanation"]
            existing.generated_at = now
        else:
            db.add(
                JobMatch(
                    candidate_id=profile.id,
                    job_id=rec["job_id"],
                    match_score=rec["match_score"],
                    score_breakdown=rec["score_breakdown"],
                    matched_skills=rec["matched_skills"],
                    missing_skills=rec["missing_skills"],
                    matched_preferred_skills=rec["matched_preferred_skills"],
                    explanation=rec["explanation"],
                    generated_at=now,
                )
            )
    db.commit()

    top_score = computed[0]["match_score"] if computed else None
    return MatchGenerateResponse(
        matches_computed=len(computed),
        total_active_jobs=len(jobs),
        semantic_method=sem_method,
        top_score=top_score,
        message=f"Computed explainable compatibility scores for {len(computed)} live job(s).",
    )


@router.get("", response_model=List[JobMatchResponse])
def list_matches(
    min_score: float = Query(default=0.0, ge=0.0, le=100.0),
    sort_by: str = Query(default="score"),  # score | newest | salary
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    matches = (
        db.query(JobMatch)
        .join(Job, Job.id == JobMatch.job_id)
        .filter(
            JobMatch.candidate_id == profile.id,
            JobMatch.match_score >= min_score,
            Job.status.in_(["active", "stale"]),
        )
        .order_by(desc(JobMatch.match_score))
        .all()
    )
    if sort_by == "newest":
        matches.sort(key=lambda m: (m.job.published_at or m.job.last_verified_at), reverse=True)
    elif sort_by == "salary":
        matches.sort(key=lambda m: (m.job.salary_max or m.job.salary_min or -1), reverse=True)

    saved_ids = _saved_ids_for(db, profile.id)
    return [_serialize_match(m, saved_ids) for m in matches[:limit]]


@router.get("/best", response_model=BestMatchResponse)
def get_best_career_match(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    profile = get_or_create_profile(db, user)
    threshold = settings.best_match_min_score

    matches = (
        db.query(JobMatch)
        .join(Job, Job.id == JobMatch.job_id)
        .filter(
            JobMatch.candidate_id == profile.id,
            Job.status == "active",
        )
        .order_by(desc(JobMatch.match_score))
        .limit(5)
        .all()
    )
    saved_ids = _saved_ids_for(db, profile.id)
    serialized = [_serialize_match(m, saved_ids) for m in matches]

    skills_list = [cs.skill.name for cs in profile.skills if cs.skill][:4]
    prefs = profile.career_preferences or {}
    target_roles = prefs.get("target_roles") or []
    suggestions = []
    if target_roles:
        suggestions.append(f"Discover live jobs for '{target_roles[0]}'")
    if skills_list:
        suggestions.append(f"Search roles matching '{' '.join(skills_list[:2])}'")
    suggestions.extend([
        "Add custom Greenhouse, Lever, or Ashby company boards in Find Jobs",
        "Try broadening location preferences to include Remote opportunities",
    ])

    if not serialized:
        return BestMatchResponse(
            has_suitable_match=False,
            min_threshold=threshold,
            best_match=None,
            top_five=[],
            reason_if_none=(
                "No job matches have been computed against active listings yet. "
                "Upload your resume, discover live jobs, and run the matching engine."
            ),
            suggested_searches=suggestions[:4],
            disclaimer=MATCH_DISCLAIMER,
        )

    top = serialized[0]
    if top.match_score < threshold:
        return BestMatchResponse(
            has_suitable_match=False,
            min_threshold=threshold,
            best_match=None,
            top_five=serialized,
            reason_if_none=(
                f"No sufficiently suitable opportunity met our minimum compatibility threshold ({threshold:.0f}/100). "
                f"The closest available listing scored {top.match_score:.1f}/100. Rather than forcing a poor fit, "
                "we recommend broadening your job discovery sources or updating your profile skills."
            ),
            suggested_searches=suggestions[:4],
            disclaimer=MATCH_DISCLAIMER,
        )

    return BestMatchResponse(
        has_suitable_match=True,
        min_threshold=threshold,
        best_match=top,
        top_five=serialized,
        reason_if_none=None,
        suggested_searches=[],
        disclaimer=MATCH_DISCLAIMER,
    )


@router.post("/compare", response_model=MatchCompareResponse)
def compare_jobs(
    payload: MatchCompareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    matches = (
        db.query(JobMatch)
        .filter(
            JobMatch.candidate_id == profile.id,
            JobMatch.job_id.in_(payload.job_ids),
        )
        .order_by(desc(JobMatch.match_score))
        .all()
    )
    if len(matches) < 2:
        raise HTTPException(
            status_code=400,
            detail="Please generate matches first and select at least 2 matched jobs to compare.",
        )
    saved_ids = _saved_ids_for(db, profile.id)
    serialized = [_serialize_match(m, saved_ids) for m in matches]
    sets = [set(m.matched_skills) for m in serialized]
    shared = sorted(set.intersection(*sets)) if sets else []
    distinct_gaps: Dict[str, List[str]] = {
        str(m.job_id): m.missing_skills for m in serialized
    }
    return MatchCompareResponse(
        matches=serialized,
        shared_matched_skills=shared,
        distinct_gaps=distinct_gaps,
    )


@router.get("/{job_id}/explanation", response_model=JobMatchResponse)
def get_match_explanation(
    job_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    match = (
        db.query(JobMatch)
        .filter(JobMatch.candidate_id == profile.id, JobMatch.job_id == job_id)
        .first()
    )
    if not match:
        # Compute on the fly for this specific job if it exists
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job listing not found.")
        computed, _ = compute_matches_for_candidate(
            _profile_to_matcher_dict(profile),
            [_job_to_matcher_dict(job)],
        )
        if not computed:
            raise HTTPException(status_code=404, detail="Could not compute match explanation.")
        rec = computed[0]
        match = JobMatch(
            candidate_id=profile.id,
            job_id=job.id,
            match_score=rec["match_score"],
            score_breakdown=rec["score_breakdown"],
            matched_skills=rec["matched_skills"],
            missing_skills=rec["missing_skills"],
            matched_preferred_skills=rec["matched_preferred_skills"],
            explanation=rec["explanation"],
        )
        db.add(match)
        db.commit()
        db.refresh(match)

    saved_ids = _saved_ids_for(db, profile.id)
    return _serialize_match(match, saved_ids)
