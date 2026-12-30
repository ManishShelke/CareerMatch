"""Resume upload, structured profile, and analysis schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SkillItem(BaseModel):
    name: str
    category: str = "Other"
    proficiency: Optional[str] = None
    evidence: Optional[str] = None
    source: str = "resume"


class EducationEntry(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    field_of_study: Optional[str] = None
    start_year: Optional[str] = None
    end_year: Optional[str] = None
    gpa_or_score: Optional[str] = None
    raw_text: Optional[str] = None


class ExperienceEntry(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    duration: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    highlights: List[str] = Field(default_factory=list)


class ProjectEntry(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)
    url: Optional[str] = None


class CareerPreferences(BaseModel):
    target_roles: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=lambda: ["India", "Bengaluru"])
    workplace_types: List[str] = Field(default_factory=list)  # Remote | Hybrid | On-site
    employment_types: List[str] = Field(default_factory=list)  # Full-time | Internship | Part-time
    min_salary: Optional[float] = None
    salary_currency: str = "INR"
    open_to_relocation: bool = True
    is_fresher: bool = False


class StructuredResumeData(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    summary: Optional[str] = None
    experience_years: Optional[float] = None
    education: List[EducationEntry] = Field(default_factory=list)
    experience: List[ExperienceEntry] = Field(default_factory=list)
    internships: List[ExperienceEntry] = Field(default_factory=list)
    projects: List[ProjectEntry] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    skills: List[SkillItem] = Field(default_factory=list)
    skills_by_category: Dict[str, List[str]] = Field(default_factory=dict)


class ResumeProfilePatchRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=64)
    location: Optional[str] = Field(default=None, max_length=255)
    linkedin_url: Optional[str] = Field(default=None, max_length=512)
    github_url: Optional[str] = Field(default=None, max_length=512)
    portfolio_url: Optional[str] = Field(default=None, max_length=512)
    summary: Optional[str] = None
    experience_years: Optional[float] = Field(default=None, ge=0, le=60)
    education: Optional[List[EducationEntry]] = None
    experience: Optional[List[ExperienceEntry]] = None
    internships: Optional[List[ExperienceEntry]] = None
    projects: Optional[List[ProjectEntry]] = None
    certifications: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    skills: Optional[List[SkillItem]] = None
    career_preferences: Optional[CareerPreferences] = None
    profile_confirmed: Optional[bool] = None


class CandidateProfileResponse(BaseModel):
    id: int
    user_id: int
    name: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    summary: Optional[str] = None
    experience_years: Optional[float] = None
    experience: List[Dict[str, Any]] = Field(default_factory=list)
    internships: List[Dict[str, Any]] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    skills: List[SkillItem] = Field(default_factory=list)
    career_preferences: Dict[str, Any] = Field(default_factory=dict)
    profile_confirmed: bool = False
    updated_at: datetime


class ResumeAnalysisRecommendation(BaseModel):
    title: str
    priority: str  # high | medium | low
    recommendation: str
    reason: str


class ATSCheckItem(BaseModel):
    check: str
    passed: bool
    detail: str


class ResumeAnalysisResponse(BaseModel):
    id: int
    resume_id: int
    overall_score: float
    dimension_scores: Dict[str, float]
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[ResumeAnalysisRecommendation]
    missing_keywords: List[str]
    suggested_skills: List[str]
    missing_information: List[str]
    ats_checks: List[ATSCheckItem]
    analysis_method: str
    disclaimer: str
    generated_at: datetime


class ResumeResponse(BaseModel):
    id: int
    original_filename: str
    mime_type: str
    file_size_bytes: int
    extracted_text: str
    structured_data: Dict[str, Any]
    extraction_warnings: List[str]
    parser_method: str
    uploaded_at: datetime
    latest_analysis: Optional[ResumeAnalysisResponse] = None
    profile_confirmed: bool = False
