"""Saved jobs bookmarking API endpoints."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_or_create_profile
from app.api.jobs import serialize_job
from app.database.session import get_db
from app.models.models import Job, JobMatch, SavedJob, User
from app.schemas.common import MessageResponse
from app.schemas.job import SavedJobCreateRequest, SavedJobResponse

router = APIRouter(prefix="/saved-jobs", tags=["Saved Jobs"])


@router.post("", response_model=SavedJobResponse, status_code=status.HTTP_201_CREATED)
def save_job(
    payload: SavedJobCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    job = db.query(Job).filter(Job.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job listing not found.")

    existing = (
        db.query(SavedJob)
        .filter(SavedJob.candidate_id == profile.id, SavedJob.job_id == payload.job_id)
        .first()
    )
    if existing:
        if payload.notes is not None:
            existing.notes = payload.notes
            db.commit()
            db.refresh(existing)
        saved = existing
    else:
        saved = SavedJob(candidate_id=profile.id, job_id=payload.job_id, notes=payload.notes)
        db.add(saved)
        db.commit()
        db.refresh(saved)

    match = db.query(JobMatch).filter(JobMatch.candidate_id == profile.id, JobMatch.job_id == job.id).first()
    scores = {job.id: match.match_score} if match else {}
    return SavedJobResponse(
        id=saved.id,
        job_id=saved.job_id,
        notes=saved.notes,
        saved_at=saved.saved_at,
        job=serialize_job(job, saved_job_ids={job.id}, match_scores=scores),
    )


@router.get("", response_model=List[SavedJobResponse])
def list_saved_jobs(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    rows = (
        db.query(SavedJob)
        .filter(SavedJob.candidate_id == profile.id)
        .order_by(desc(SavedJob.saved_at))
        .all()
    )
    match_scores = {
        jm.job_id: jm.match_score
        for jm in db.query(JobMatch.job_id, JobMatch.match_score).filter(JobMatch.candidate_id == profile.id).all()
    }
    saved_ids = {r.job_id for r in rows}
    return [
        SavedJobResponse(
            id=r.id,
            job_id=r.job_id,
            notes=r.notes,
            saved_at=r.saved_at,
            job=serialize_job(r.job, saved_job_ids=saved_ids, match_scores=match_scores),
        )
        for r in rows
    ]


@router.delete("/{saved_id}", response_model=MessageResponse)
def delete_saved_job(
    saved_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    record = (
        db.query(SavedJob)
        .filter(SavedJob.candidate_id == profile.id)
        .filter((SavedJob.id == saved_id) | (SavedJob.job_id == saved_id))
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Saved job not found.")
    db.delete(record)
    db.commit()
    return MessageResponse(message="Removed from saved jobs.")
