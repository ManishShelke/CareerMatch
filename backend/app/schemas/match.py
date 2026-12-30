"""Job matching, recommendation, and Best Career Match schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.job import JobResponse


class ScoreBreakdown(BaseModel):
    skills: float
    semantic: float
    experience: float
    role: float
    education: float
    preferences: float
    weights: Dict[str, float]


class MatchExplanation(BaseModel):
    summary: str
    reasons: List[str] = Field(default_factory=list)
    concerns: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    experience_compatibility: str
    location_compatibility: str
    education_compatibility: str
    semantic_method: str
    disclaimer: str


class JobMatchResponse(BaseModel):
    id: int
    job_id: int
    match_score: float
    score_breakdown: ScoreBreakdown
    matched_skills: List[str]
    missing_skills: List[str]
    matched_preferred_skills: List[str]
    explanation: MatchExplanation
    generated_at: datetime
    job: JobResponse


class MatchGenerateRequest(BaseModel):
    force_refresh: bool = False
    include_stale: bool = False


class MatchGenerateResponse(BaseModel):
    matches_computed: int
    total_active_jobs: int
    semantic_method: str
    top_score: Optional[float] = None
    message: str


class BestMatchResponse(BaseModel):
    has_suitable_match: bool
    min_threshold: float
    best_match: Optional[JobMatchResponse] = None
    top_five: List[JobMatchResponse] = Field(default_factory=list)
    reason_if_none: Optional[str] = None
    suggested_searches: List[str] = Field(default_factory=list)
    disclaimer: str


class MatchCompareRequest(BaseModel):
    job_ids: List[int] = Field(min_length=2, max_length=4)


class MatchCompareResponse(BaseModel):
    matches: List[JobMatchResponse]
    shared_matched_skills: List[str]
    distinct_gaps: Dict[str, List[str]]
