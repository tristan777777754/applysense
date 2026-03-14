from typing import List, Optional
from pydantic import BaseModel, Field


class ResumeProfile(BaseModel):
    name: Optional[str] = None
    summary: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    experience: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)


class JobDescription(BaseModel):
    title: str
    company: Optional[str] = None
    source_id: Optional[str] = None
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    raw_text: str


class MatchScore(BaseModel):
    overall_score: float
    fit_band: str
    skill_overlap_score: float
    keyword_coverage_score: float
    semantic_similarity_score: float
    extracted_job_keywords: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    reasoning: str


class TailoringOutput(BaseModel):
    resume_summary: str
    rewritten_bullets: List[str] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    interview_talking_points: List[str] = Field(default_factory=list)
    generation_mode: Optional[str] = None
    generation_note: Optional[str] = None


class AnalysisResponse(BaseModel):
    match: MatchScore
    tailoring: TailoringOutput


class ComparisonRequest(BaseModel):
    resume: ResumeProfile
    jobs: List[JobDescription] = Field(default_factory=list)


class ComparisonItem(BaseModel):
    rank: int
    title: str
    company: Optional[str] = None
    source_id: Optional[str] = None
    overall_score: float
    fit_band: str
    strengths: List[str] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    reasoning: str
    analysis: AnalysisResponse


class ComparisonResponse(BaseModel):
    comparisons: List[ComparisonItem] = Field(default_factory=list)
