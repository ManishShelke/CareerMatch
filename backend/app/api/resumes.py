"""Resume upload, parsing, private download, profile review/editing, and analysis API endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_or_create_profile
from app.core.config import get_settings
from app.database.session import get_db
from app.models.models import (
    CandidateProfile,
    CandidateSkill,
    Job,
    JobSkill,
    Resume,
    ResumeAnalysis,
    Skill,
    User,
)
from app.schemas.common import MessageResponse
from app.schemas.resume import (
    CandidateProfileResponse,
    ResumeAnalysisResponse,
    ResumeProfilePatchRequest,
    ResumeResponse,
    SkillItem,
)
from app.services.resume_analyzer.analyzer import analyze_resume
from app.services.resume_parser.extractor import extract_resume_text
from app.services.resume_parser.parser import parse_resume_hybrid
from app.utils.file_validation import safe_delete_file, validate_and_save_resume
from app.utils.skills_taxonomy import canonicalize_skill, group_skills_by_category

router = APIRouter(tags=["Resumes & Profile"])


def _get_or_create_skill(db: Session, name: str, category: str | None = None) -> Skill:
    canon, inferred_cat = canonicalize_skill(name)
    skill = db.query(Skill).filter(Skill.name == canon).first()
    if skill:
        return skill
    skill = Skill(name=canon, category=category if category and category != "Other" else inferred_cat)
    db.add(skill)
    db.flush()
    return skill


def _analysis_to_schema(analysis: ResumeAnalysis | None) -> ResumeAnalysisResponse | None:
    if not analysis:
        return None
    return ResumeAnalysisResponse(
        id=analysis.id,
        resume_id=analysis.resume_id,
        overall_score=analysis.overall_score,
        dimension_scores=analysis.dimension_scores or {},
        strengths=analysis.strengths or [],
        weaknesses=analysis.weaknesses or [],
        recommendations=analysis.recommendations or [],
        missing_keywords=analysis.missing_keywords or [],
        suggested_skills=analysis.suggested_skills or [],
        missing_information=analysis.missing_information or [],
        ats_checks=analysis.ats_checks or [],
        analysis_method=analysis.analysis_method,
        disclaimer=analysis.disclaimer,
        generated_at=analysis.generated_at,
    )


def _resume_to_schema(resume: Resume, profile: CandidateProfile | None) -> ResumeResponse:
    latest = resume.analyses[-1] if resume.analyses else None
    return ResumeResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        mime_type=resume.mime_type,
        file_size_bytes=resume.file_size_bytes,
        extracted_text=resume.extracted_text,
        structured_data=resume.structured_data or {},
        extraction_warnings=resume.extraction_warnings or [],
        parser_method=resume.parser_method,
        uploaded_at=resume.uploaded_at,
        latest_analysis=_analysis_to_schema(latest),
        profile_confirmed=profile.profile_confirmed if profile else False,
    )


def _profile_to_schema(profile: CandidateProfile) -> CandidateProfileResponse:
    skills = [
        SkillItem(
            name=cs.skill.name,
            category=cs.skill.category,
            proficiency=cs.proficiency,
            evidence=cs.evidence,
            source=cs.source,
        )
        for cs in profile.skills
    ]
    return CandidateProfileResponse(
        id=profile.id,
        user_id=profile.user_id,
        name=profile.name,
        phone=profile.phone,
        location=profile.location,
        linkedin_url=profile.linkedin_url,
        github_url=profile.github_url,
        portfolio_url=profile.portfolio_url,
        summary=profile.summary,
        experience_years=profile.experience_years,
        experience=profile.experience or [],
        internships=profile.internships or [],
        education=profile.education or [],
        projects=profile.projects or [],
        certifications=profile.certifications or [],
        achievements=profile.achievements or [],
        skills=skills,
        career_preferences=profile.career_preferences or {},
        profile_confirmed=profile.profile_confirmed,
        updated_at=profile.updated_at,
    )


def _sync_profile_from_structured(db: Session, profile: CandidateProfile, structured: dict) -> None:
    """Populate candidate profile from parsed resume without overwriting user-confirmed values blindly."""
    profile.name = structured.get("full_name") or profile.name
    profile.phone = structured.get("phone") or profile.phone
    profile.location = structured.get("location") or profile.location
    profile.linkedin_url = structured.get("linkedin_url") or profile.linkedin_url
    profile.github_url = structured.get("github_url") or profile.github_url
    profile.portfolio_url = structured.get("portfolio_url") or profile.portfolio_url
    profile.summary = structured.get("summary") or profile.summary
    if structured.get("experience_years") is not None:
        profile.experience_years = structured["experience_years"]
    profile.experience = structured.get("experience") or []
    profile.internships = structured.get("internships") or []
    profile.education = structured.get("education") or []
    profile.projects = structured.get("projects") or []
    profile.certifications = structured.get("certifications") or []
    profile.achievements = structured.get("achievements") or []
    profile.profile_confirmed = False

    # Replace resume-sourced skills while preserving any manually added skills
    existing_manual = {
        cs.skill.name.lower()
        for cs in profile.skills
        if cs.source == "user_confirmed"
    }
    db.query(CandidateSkill).filter(
        CandidateSkill.candidate_id == profile.id,
        CandidateSkill.source == "resume",
    ).delete()
    db.flush()

    seen_added = set(existing_manual)
    for item in structured.get("skills") or []:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        sk = _get_or_create_skill(db, item["name"], item.get("category"))
        if sk.name.lower() in seen_added:
            continue
        seen_added.add(sk.name.lower())
        db.add(
            CandidateSkill(
                candidate_id=profile.id,
                skill_id=sk.id,
                proficiency=item.get("proficiency"),
                evidence=item.get("evidence"),
                source="resume",
            )
        )


def _gather_market_skills(db: Session) -> List[str]:
    rows = (
        db.query(Skill.name)
        .join(JobSkill, JobSkill.skill_id == Skill.id)
        .join(Job, Job.id == JobSkill.job_id)
        .filter(Job.status == "active")
        .all()
    )
    return [r[0] for r in rows]


@router.get("/profile", response_model=CandidateProfileResponse)
def get_my_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_or_create_profile(db, user)
    return _profile_to_schema(profile)


@router.patch("/profile", response_model=CandidateProfileResponse)
def update_my_profile(
    payload: ResumeProfilePatchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_or_create_profile(db, user)
    _apply_profile_patch(db, profile, payload)
    db.commit()
    db.refresh(profile)
    return _profile_to_schema(profile)


def _apply_profile_patch(db: Session, profile: CandidateProfile, payload: ResumeProfilePatchRequest) -> None:
    if payload.full_name is not None:
        profile.name = payload.full_name.strip() or None
    if payload.phone is not None:
        profile.phone = payload.phone.strip() or None
    if payload.location is not None:
        profile.location = payload.location.strip() or None
    if payload.linkedin_url is not None:
        profile.linkedin_url = payload.linkedin_url.strip() or None
    if payload.github_url is not None:
        profile.github_url = payload.github_url.strip() or None
    if payload.portfolio_url is not None:
        profile.portfolio_url = payload.portfolio_url.strip() or None
    if payload.summary is not None:
        profile.summary = payload.summary.strip() or None
    if payload.experience_years is not None:
        profile.experience_years = payload.experience_years
    if payload.education is not None:
        profile.education = [e.model_dump() for e in payload.education]
    if payload.experience is not None:
        profile.experience = [e.model_dump() for e in payload.experience]
    if payload.internships is not None:
        profile.internships = [e.model_dump() for e in payload.internships]
    if payload.projects is not None:
        profile.projects = [p.model_dump() for p in payload.projects]
    if payload.certifications is not None:
        profile.certifications = payload.certifications
    if payload.achievements is not None:
        profile.achievements = payload.achievements
    if payload.career_preferences is not None:
        profile.career_preferences = payload.career_preferences.model_dump()
    if payload.profile_confirmed is not None:
        profile.profile_confirmed = payload.profile_confirmed

    if payload.skills is not None:
        db.query(CandidateSkill).filter(CandidateSkill.candidate_id == profile.id).delete()
        db.flush()
        seen = set()
        for sk_item in payload.skills:
            if not sk_item.name or not sk_item.name.strip():
                continue
            sk = _get_or_create_skill(db, sk_item.name, sk_item.category)
            if sk.id in seen:
                continue
            seen.add(sk.id)
            db.add(
                CandidateSkill(
                    candidate_id=profile.id,
                    skill_id=sk.id,
                    proficiency=sk_item.proficiency,
                    evidence=sk_item.evidence,
                    source="user_confirmed",
                )
            )


@router.get("/resumes", response_model=List[ResumeResponse])
def list_resumes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_or_create_profile(db, user)
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )
    return [_resume_to_schema(r, profile) for r in resumes]


@router.post("/resumes/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved_path, canonical_mime, size_bytes, raw_bytes = await validate_and_save_resume(file, user.id)
    extracted_text, warnings = extract_resume_text(saved_path, raw_bytes)

    if not extracted_text.strip():
        warnings.append("Limited or empty text extracted; you can review and enter your profile details manually.")

    structured, parser_method = await parse_resume_hybrid(extracted_text)

    resume = Resume(
        user_id=user.id,
        original_filename=(file.filename or "resume")[:255],
        mime_type=canonical_mime,
        file_size_bytes=size_bytes,
        file_path=str(saved_path),
        extracted_text=extracted_text,
        structured_data=structured,
        extraction_warnings=warnings,
        parser_method=parser_method,
    )
    db.add(resume)
    db.flush()

    profile = get_or_create_profile(db, user)
    _sync_profile_from_structured(db, profile, structured)

    # Automatically run initial resume quality analysis
    market_skills = _gather_market_skills(db)
    analysis_data = await analyze_resume(extracted_text, structured, market_skills)
    analysis = ResumeAnalysis(resume_id=resume.id, **analysis_data)
    db.add(analysis)

    db.commit()
    db.refresh(resume)
    db.refresh(profile)
    return _resume_to_schema(resume, profile)


@router.get("/resumes/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    profile = get_or_create_profile(db, user)
    return _resume_to_schema(resume, profile)


@router.get("/resumes/{resume_id}/file")
def download_resume_file(
    resume_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Auth-gated private resume file download. Uploaded resumes are never exposed publicly."""
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    settings = get_settings()
    target = Path(resume.file_path).resolve()
    if settings.upload_path not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail="Resume file not found on storage.")
    return FileResponse(
        path=target,
        media_type=resume.mime_type,
        filename=resume.original_filename,
        headers={"X-Content-Type-Options": "nosniff", "Content-Disposition": f'attachment; filename="{Path(resume.original_filename).name}"'},
    )


@router.post("/resumes/{resume_id}/analyze", response_model=ResumeAnalysisResponse)
async def run_resume_analysis(
    resume_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    market_skills = _gather_market_skills(db)
    analysis_data = await analyze_resume(resume.extracted_text, resume.structured_data or {}, market_skills)
    analysis = ResumeAnalysis(resume_id=resume.id, **analysis_data)
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return _analysis_to_schema(analysis)


@router.patch("/resumes/{resume_id}/profile", response_model=CandidateProfileResponse)
def patch_resume_profile(
    resume_id: int,
    payload: ResumeProfilePatchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    profile = get_or_create_profile(db, user)
    _apply_profile_patch(db, profile, payload)

    # Mirror confirmed edits back into resume.structured_data so re-analysis stays accurate
    updated = dict(resume.structured_data or {})
    if payload.full_name is not None:
        updated["full_name"] = profile.name
    if payload.phone is not None:
        updated["phone"] = profile.phone
    if payload.location is not None:
        updated["location"] = profile.location
    if payload.linkedin_url is not None:
        updated["linkedin_url"] = profile.linkedin_url
    if payload.github_url is not None:
        updated["github_url"] = profile.github_url
    if payload.portfolio_url is not None:
        updated["portfolio_url"] = profile.portfolio_url
    if payload.summary is not None:
        updated["summary"] = profile.summary
    if payload.experience_years is not None:
        updated["experience_years"] = profile.experience_years
    if payload.education is not None:
        updated["education"] = profile.education
    if payload.experience is not None:
        updated["experience"] = profile.experience
    if payload.internships is not None:
        updated["internships"] = profile.internships
    if payload.projects is not None:
        updated["projects"] = profile.projects
    if payload.certifications is not None:
        updated["certifications"] = profile.certifications
    if payload.achievements is not None:
        updated["achievements"] = profile.achievements
    if payload.skills is not None:
        db.flush()
        db.refresh(profile)
        skill_dicts = [
            {
                "name": cs.skill.name,
                "category": cs.skill.category,
                "proficiency": cs.proficiency,
                "evidence": cs.evidence,
                "source": cs.source,
            }
            for cs in profile.skills
        ]
        updated["skills"] = skill_dicts
        updated["skills_by_category"] = group_skills_by_category(skill_dicts)
    resume.structured_data = updated

    db.commit()
    db.refresh(profile)
    return _profile_to_schema(profile)


@router.delete("/resumes/{resume_id}", response_model=MessageResponse)
def delete_resume(
    resume_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    safe_delete_file(resume.file_path)
    db.delete(resume)
    db.commit()
    return MessageResponse(message="Resume deleted successfully.")
