"""Career gap analysis and 30/60/90-day roadmap schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class GapSkillItem(BaseModel):
    skill: str
    category: str
    demand_count: int
    demand_percent: float
    priority: str  # high | medium | low
    origin: str = "market_suggestion"  # verified_resume | market_suggestion


class ResourceLink(BaseModel):
    title: str
    url: str
    type: str  # official_docs | guide | specification
    skill: str
    verified: bool = True


class ProjectIdea(BaseModel):
    title: str
    description: str
    skills_practiced: List[str]
    difficulty: str  # beginner | intermediate | advanced
    origin: str = "ai_suggestion"


class GapAnalysisRequest(BaseModel):
    target_role: Optional[str] = None
    job_ids: List[int] = Field(default_factory=list)


class GapAnalysisResponse(BaseModel):
    target_role: str
    jobs_analyzed: int
    existing_skills: List[str]
    missing_skills: List[GapSkillItem]
    high_priority_skills: List[str]
    recommended_certifications: List[str]
    learning_resources: List[ResourceLink]
    suggested_projects: List[ProjectIdea]
    coverage_percent: float
    data_note: str
    generated_at: datetime


class RoadmapPhase(BaseModel):
    phase: str  # Days 1-30 | Days 31-60 | Days 61-90
    goal: str
    focus_skills: List[str]
    weekly_plan: List[Dict[str, Any]]
    deliverables: List[str]


class RoadmapRequest(BaseModel):
    target_role: Optional[str] = None
    hours_per_week: int = Field(default=10, ge=2, le=50)
    use_llm: bool = True


class CareerRoadmapResponse(BaseModel):
    id: int
    target_role: str
    existing_skills_from_resume: List[str]
    suggested_target_skills: List[str]
    phases: List[RoadmapPhase]
    learning_resources: List[ResourceLink]
    suggested_projects: List[ProjectIdea]
    recommended_certifications: List[str]
    generation_method: str
    disclaimer: str
    generated_at: datetime
