"""Job listing, advanced search, live discovery, refresh, and source logs API endpoints."""

from __future__ import annotations

import math
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_or_create_profile, get_optional_user
from app.database.session import get_db
from app.models.models import Job, JobMatch, JobSourceRun, SavedJob, User
from app.schemas.common import PaginatedResponse
from app.schemas.job import (
    JobDiscoverRequest,
    JobDiscoverResponse,
    JobRefreshResponse,
    JobResponse,
    JobSearchRequest,
    JobSourceRunResponse,
)
from app.services.job_discovery.service import discover_jobs, update_job_freshness
from app.services.job_discovery.sources import DEFAULT_ATS_SOURCES

router = APIRouter(prefix="/jobs", tags=["Jobs & Discovery"])


def serialize_job(
    job: Job,
    *,
    saved_job_ids: set[int] | None = None,
    match_scores: dict[int, float] | None = None,
) -> JobResponse:
    req_skills = [js.skill.name for js in job.skills if js.requirement_type == "required" and js.skill]
    pref_skills = [js.skill.name for js in job.skills if js.requirement_type == "preferred" and js.skill]
    return JobResponse(
        id=job.id,
        external_id=job.external_id,
        title=job.title,
        company=job.company,
        company_logo_url=job.company_logo_url,
        description=job.description,
        responsibilities=job.responsibilities or [],
        required_qualifications=job.required_qualifications or [],
        location=job.location,
        country=job.country,
        salary=job.salary,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        experience_min=job.experience_min,
        experience_max=job.experience_max,
        employment_type=job.employment_type,
        workplace_type=job.workplace_type,
        education_requirement=job.education_requirement,
        department=job.department,
        source_platform=job.source_platform,
        source_url=job.source_url,
        apply_url=job.apply_url,
        published_at=job.published_at,
        application_deadline=job.application_deadline,
        retrieved_at=job.retrieved_at,
        last_verified_at=job.last_verified_at,
        verification_status=job.verification_status,
        status=job.status,
        required_skills=req_skills,
        preferred_skills=pref_skills,
        is_saved=(job.id in saved_job_ids) if saved_job_ids else False,
        match_score=match_scores.get(job.id) if match_scores else None,
    )


def _user_job_overlays(db: Session, user: Optional[User]) -> tuple[set[int], dict[int, float]]:
    if not user:
        return set(), {}
    profile = get_or_create_profile(db, user)
    saved_ids = {sj.job_id for sj in db.query(SavedJob.job_id).filter(SavedJob.candidate_id == profile.id).all()}
    scores = {
        jm.job_id: jm.match_score
        for jm in db.query(JobMatch.job_id, JobMatch.match_score).filter(JobMatch.candidate_id == profile.id).all()
    }
    return saved_ids, scores


def _execute_search(db: Session, req: JobSearchRequest, user: Optional[User]) -> PaginatedResponse[JobResponse]:
    q = db.query(Job)
    if req.include_stale:
        q = q.filter(Job.status.in_(["active", "stale"]))
    else:
        q = q.filter(Job.status == "active")

    if req.query and req.query.strip():
        like = f"%{req.query.strip()}%"
        q = q.filter(or_(Job.title.ilike(like), Job.company.ilike(like), Job.description.ilike(like)))
    if req.title and req.title.strip():
        q = q.filter(Job.title.ilike(f"%{req.title.strip()}%"))
    if req.company and req.company.strip():
        q = q.filter(Job.company.ilike(f"%{req.company.strip()}%"))
    if req.location and req.location.strip():
        loc = req.location.strip()
        if loc.lower() in ("bengaluru", "bangalore"):
            q = q.filter(or_(Job.location.ilike("%bengaluru%"), Job.location.ilike("%bangalore%")))
        else:
            q = q.filter(or_(Job.location.ilike(f"%{loc}%"), Job.country.ilike(f"%{loc}%")))
    if req.employment_type and req.employment_type.strip():
        q = q.filter(Job.employment_type.ilike(req.employment_type.strip()))
    if req.workplace_type and req.workplace_type.strip():
        q = q.filter(Job.workplace_type.ilike(req.workplace_type.strip()))
    if req.internship_only:
        q = q.filter(or_(Job.employment_type.ilike("internship"), Job.title.ilike("%intern%")))
    if req.fresher_only:
        q = q.filter(
            or_(
                Job.experience_min.is_(None),
                Job.experience_min <= 1.0,
                Job.title.ilike("%fresher%"),
                Job.title.ilike("%graduate%"),
                Job.title.ilike("%intern%"),
            )
        )
    if req.experience_level:
        lvl = req.experience_level.lower().strip()
        if lvl == "fresher":
            q = q.filter(or_(Job.experience_min.is_(None), Job.experience_min == 0))
        elif lvl == "0-1":
            q = q.filter(or_(Job.experience_min.is_(None), Job.experience_min <= 1))
        elif lvl == "1-3":
            q = q.filter(or_(Job.experience_min.is_(None), (Job.experience_min <= 3)))
        elif lvl == "3-5":
            q = q.filter(Job.experience_min >= 2, Job.experience_min <= 5)
        elif lvl == "5+":
            q = q.filter(Job.experience_min >= 5)

    if req.min_salary is not None:
        q = q.filter(or_(Job.salary_max >= req.min_salary, Job.salary_min >= req.min_salary))
    if req.max_salary is not None:
        q = q.filter(or_(Job.salary_min <= req.max_salary, Job.salary_max <= req.max_salary))

    all_rows = q.order_by(desc(Job.published_at), desc(Job.last_verified_at)).all()

    # Skill filtering in Python cleanly matches canonical skills
    if req.skills:
        wanted = {s.strip().lower() for s in req.skills if s.strip()}
        all_rows = [
            job for job in all_rows
            if wanted & {js.skill.name.lower() for js in job.skills if js.skill}
        ]

    saved_ids, match_scores = _user_job_overlays(db, user)

    # Sort
    if req.sort_by == "salary":
        all_rows.sort(key=lambda j: (j.salary_max or j.salary_min or -1), reverse=True)
    elif req.sort_by == "company":
        all_rows.sort(key=lambda j: j.company.lower())
    elif req.sort_by == "match" and match_scores:
        all_rows.sort(key=lambda j: match_scores.get(j.id, -1), reverse=True)

    total = len(all_rows)
    total_pages = max(1, math.ceil(total / req.page_size))
    start = (req.page - 1) * req.page_size
    page_rows = all_rows[start : start + req.page_size]

    return PaginatedResponse(
        items=[serialize_job(j, saved_job_ids=saved_ids, match_scores=match_scores) for j in page_rows],
        total=total,
        page=req.page,
        page_size=req.page_size,
        total_pages=total_pages,
    )


@router.get("/sources/default")
def list_default_sources():
    return [
        {
            "platform": s.platform,
            "identifier": s.identifier,
            "company_name": s.company_name,
            "region_note": s.region_note,
        }
        for s in DEFAULT_ATS_SOURCES
    ]


@router.get("/sources/runs", response_model=List[JobSourceRunResponse])
def list_source_runs(
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    runs = (
        db.query(JobSourceRun)
        .order_by(desc(JobSourceRun.id))
        .limit(limit)
        .all()
    )
    return [JobSourceRunResponse.model_validate(r) for r in runs]


@router.post("/search", response_model=PaginatedResponse[JobResponse])
def search_jobs(
    payload: JobSearchRequest,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return _execute_search(db, payload, user)


@router.get("", response_model=PaginatedResponse[JobResponse])
def list_jobs(
    query: Optional[str] = None,
    location: Optional[str] = None,
    workplace_type: Optional[str] = None,
    employment_type: Optional[str] = None,
    fresher_only: bool = False,
    internship_only: bool = False,
    sort_by: str = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    req = JobSearchRequest(
        query=query,
        location=location,
        workplace_type=workplace_type,
        employment_type=employment_type,
        fresher_only=fresher_only,
        internship_only=internship_only,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )
    return _execute_search(db, req, user)


@router.post("/discover", response_model=JobDiscoverResponse)
async def trigger_job_discovery(
    payload: JobDiscoverRequest,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = await discover_jobs(
        db,
        query=payload.query,
        location=payload.location,
        use_default_sources=payload.use_default_sources,
        custom_ats_sources=[c.model_dump() for c in payload.custom_ats_sources],
        career_page_urls=payload.career_page_urls,
        use_search_provider=payload.use_search_provider,
        max_jobs_per_source=payload.max_jobs_per_source,
    )
    return JobDiscoverResponse(
        sources_attempted=result["sources_attempted"],
        sources_succeeded=result["sources_succeeded"],
        sources_failed=result["sources_failed"],
        jobs_fetched=result["jobs_fetched"],
        jobs_created=result["jobs_created"],
        jobs_updated=result["jobs_updated"],
        duplicates_skipped=result["duplicates_skipped"],
        runs=[JobSourceRunResponse.model_validate(r) for r in result["runs"]],
        message=result["message"],
    )


@router.post("/refresh", response_model=JobRefreshResponse)
async def refresh_jobs(
    run_discovery: bool = True,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    disc_resp = None
    if run_discovery:
        disc = await discover_jobs(db, use_default_sources=True, max_jobs_per_source=40)
        disc_resp = JobDiscoverResponse(
            sources_attempted=disc["sources_attempted"],
            sources_succeeded=disc["sources_succeeded"],
            sources_failed=disc["sources_failed"],
            jobs_fetched=disc["jobs_fetched"],
            jobs_created=disc["jobs_created"],
            jobs_updated=disc["jobs_updated"],
            duplicates_skipped=disc["duplicates_skipped"],
            runs=[JobSourceRunResponse.model_validate(r) for r in disc["runs"]],
            message=disc["message"],
        )
    freshness = update_job_freshness(db)
    return JobRefreshResponse(
        active_jobs=freshness["active_jobs"],
        marked_stale=freshness["marked_stale"],
        marked_expired=freshness["marked_expired"],
        discovery=disc_resp,
        message=(
            f"Refreshed listing freshness: {freshness['active_jobs']} active, "
            f"{freshness['marked_stale']} marked stale, {freshness['marked_expired']} expired."
        ),
    )


@router.get("/{job_id}", response_model=JobResponse)
def get_job_detail(
    job_id: int,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job listing not found.")
    saved_ids, match_scores = _user_job_overlays(db, user)
    return serialize_job(job, saved_job_ids=saved_ids, match_scores=match_scores)
