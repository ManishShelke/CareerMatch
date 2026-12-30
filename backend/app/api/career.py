"""Career gap analysis and 30/60/90-day roadmap API endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_or_create_profile
from app.database.session import get_db
from app.models.models import CareerRoadmap, Job, User
from app.schemas.career import (
    CareerRoadmapResponse,
    GapAnalysisRequest,
    GapAnalysisResponse,
    RoadmapRequest,
)
from app.services.career_advisor.advisor import (
    compute_skill_gap_analysis,
    generate_career_roadmap,
)

router = APIRouter(prefix="/career", tags=["Career Growth & Roadmap"])


def _resolve_target_role(explicit: Optional[str], profile) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    prefs = profile.career_preferences or {}
    targets = prefs.get("target_roles") or []
    if targets:
        return str(targets[0])
    for exp in profile.experience or []:
        if isinstance(exp, dict) and exp.get("title"):
            return str(exp["title"])
    return "Software Engineer"


def _jobs_for_role(db: Session, target_role: str, explicit_ids: Optional[List[int]] = None) -> List[dict]:
    q = db.query(Job).filter(Job.status.in_(["active", "stale"]))
    if explicit_ids:
        rows = q.filter(Job.id.in_(explicit_ids)).all()
    else:
        all_rows = q.limit(120).all()
        tokens = [t for t in target_role.lower().split() if len(t) > 2]
        matched = [
            j for j in all_rows
            if any(tok in j.title.lower() or tok in j.description.lower()[:600] for tok in tokens)
        ] if tokens else all_rows
        rows = matched or all_rows

    return [
        {
            "id": j.id,
            "title": j.title,
            "required_skills": [js.skill.name for js in j.skills if js.requirement_type == "required" and js.skill],
            "preferred_skills": [js.skill.name for js in j.skills if js.requirement_type == "preferred" and js.skill],
        }
        for j in rows
    ]


@router.post("/gap-analysis", response_model=GapAnalysisResponse)
def run_gap_analysis(
    payload: GapAnalysisRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opts = payload or GapAnalysisRequest()
    profile = get_or_create_profile(db, user)
    target_role = _resolve_target_role(opts.target_role, profile)
    existing_skills = [cs.skill.name for cs in profile.skills if cs.skill]
    jobs = _jobs_for_role(db, target_role, opts.job_ids or None)

    data = compute_skill_gap_analysis(
        existing_skills=existing_skills,
        target_role=target_role,
        jobs=jobs,
    )
    return GapAnalysisResponse.model_validate(data)


@router.post("/roadmap", response_model=CareerRoadmapResponse)
async def create_roadmap(
    payload: RoadmapRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    opts = payload or RoadmapRequest()
    profile = get_or_create_profile(db, user)
    target_role = _resolve_target_role(opts.target_role, profile)
    existing_skills = [cs.skill.name for cs in profile.skills if cs.skill]
    jobs = _jobs_for_role(db, target_role)

    roadmap_data = await generate_career_roadmap(
        existing_skills=existing_skills,
        target_role=target_role,
        jobs=jobs,
        hours_per_week=opts.hours_per_week,
        use_llm=opts.use_llm,
    )

    record = CareerRoadmap(
        candidate_id=profile.id,
        target_role=target_role,
        roadmap_data=roadmap_data,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return CareerRoadmapResponse(
        id=record.id,
        target_role=record.target_role,
        existing_skills_from_resume=roadmap_data["existing_skills_from_resume"],
        suggested_target_skills=roadmap_data["suggested_target_skills"],
        phases=roadmap_data["phases"],
        learning_resources=roadmap_data["learning_resources"],
        suggested_projects=roadmap_data["suggested_projects"],
        recommended_certifications=roadmap_data["recommended_certifications"],
        generation_method=roadmap_data["generation_method"],
        disclaimer=roadmap_data["disclaimer"],
        generated_at=record.generated_at,
    )


@router.get("/roadmap", response_model=List[CareerRoadmapResponse])
def get_roadmaps(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    records = (
        db.query(CareerRoadmap)
        .filter(CareerRoadmap.candidate_id == profile.id)
        .order_by(desc(CareerRoadmap.generated_at))
        .limit(10)
        .all()
    )
    results = []
    for r in records:
        d = r.roadmap_data or {}
        results.append(
            CareerRoadmapResponse(
                id=r.id,
                target_role=r.target_role,
                existing_skills_from_resume=d.get("existing_skills_from_resume") or [],
                suggested_target_skills=d.get("suggested_target_skills") or [],
                phases=d.get("phases") or [],
                learning_resources=d.get("learning_resources") or [],
                suggested_projects=d.get("suggested_projects") or [],
                recommended_certifications=d.get("recommended_certifications") or [],
                generation_method=d.get("generation_method") or "structured_planner",
                disclaimer=d.get("disclaimer") or "",
                generated_at=r.generated_at,
            )
        )
    return results
