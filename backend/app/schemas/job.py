"""Job listing, discovery, search, and source run schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class JobSkillOut(BaseModel):
    name: str
    category: str
    requirement_type: str  # required | preferred


class JobResponse(BaseModel):
    id: int
    external_id: Optional[str] = None
    title: str
    company: str
    company_logo_url: Optional[str] = None
    description: str
    responsibilities: List[str] = Field(default_factory=list)
    required_qualifications: List[str] = Field(default_factory=list)
    location: str
    country: Optional[str] = None
    salary: Optional[str] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    experience_min: Optional[float] = None
    experience_max: Optional[float] = None
    employment_type: str
    workplace_type: str
    education_requirement: Optional[str] = None
    department: Optional[str] = None
    source_platform: str
    source_url: str
    apply_url: str
    published_at: Optional[datetime] = None
    application_deadline: Optional[datetime] = None
    retrieved_at: datetime
    last_verified_at: datetime
    verification_status: str
    status: str
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    is_saved: bool = False
    match_score: Optional[float] = None


class JobSearchRequest(BaseModel):
    query: Optional[str] = None
    title: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    company: Optional[str] = None
    location: Optional[str] = None
    min_salary: Optional[float] = Field(default=None, ge=0)
    max_salary: Optional[float] = Field(default=None, ge=0)
    experience_level: Optional[str] = None  # fresher | 0-1 | 1-3 | 3-5 | 5+
    employment_type: Optional[str] = None   # Full-time | Part-time | Internship | Contract
    workplace_type: Optional[str] = None    # Remote | Hybrid | On-site
    fresher_only: bool = False
    internship_only: bool = False
    include_stale: bool = False
    sort_by: str = "newest"  # newest | salary | company | match
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class CustomATSSource(BaseModel):
    platform: str  # greenhouse | lever | lever_eu | ashby
    identifier: str = Field(min_length=1, max_length=128)
    company_name: Optional[str] = Field(default=None, max_length=255)


class JobDiscoverRequest(BaseModel):
    query: Optional[str] = None
    location: Optional[str] = "India"
    use_default_sources: bool = True
    custom_ats_sources: List[CustomATSSource] = Field(default_factory=list)
    career_page_urls: List[str] = Field(default_factory=list)
    use_search_provider: bool = False
    max_jobs_per_source: int = Field(default=50, ge=1, le=200)


class JobSourceRunResponse(BaseModel):
    id: int
    source_platform: str
    source_identifier: str
    status: str
    jobs_fetched: int
    jobs_saved: int
    error_message: Optional[str] = None
    started_at: datetime
    finished_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class JobDiscoverResponse(BaseModel):
    sources_attempted: int
    sources_succeeded: int
    sources_failed: int
    jobs_fetched: int
    jobs_created: int
    jobs_updated: int
    duplicates_skipped: int
    runs: List[JobSourceRunResponse]
    message: str


class JobRefreshResponse(BaseModel):
    active_jobs: int
    marked_stale: int
    marked_expired: int
    discovery: Optional[JobDiscoverResponse] = None
    message: str


class SavedJobCreateRequest(BaseModel):
    job_id: int
    notes: Optional[str] = Field(default=None, max_length=2000)


class SavedJobResponse(BaseModel):
    id: int
    job_id: int
    notes: Optional[str] = None
    saved_at: datetime
    job: JobResponse
