from fastapi import FastAPI, HTTPException

import httpx

from .generation import build_tailoring_output
from .parsing import fetch_job_text_from_url, parse_job_text
from .schemas import (
    AnalysisResponse,
    ComparisonItem,
    ComparisonRequest,
    ComparisonResponse,
    JobDescription,
    MatchScore,
    ResumeProfile,
)
from .scoring import (
    classify_fit_band,
    extract_keywords,
    keyword_coverage_score,
    normalize_terms,
    overlap_score,
    semantic_similarity_score,
    weighted_score,
)

app = FastAPI(title="AI Job Copilot", version="0.4.0")


@app.get("/")
def root():
    return {"message": "AI Job Copilot API is running."}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/parse-job-url", response_model=JobDescription)
def parse_job_url(url: str):
    try:
        text = fetch_job_text_from_url(url)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=400, detail=f"Unable to fetch job URL: {exc}") from exc
    if not text:
        raise HTTPException(status_code=400, detail="Fetched page did not contain readable job text")
    return parse_job_text(text)


def analyze_resume_job(resume: ResumeProfile, job: JobDescription) -> AnalysisResponse:
    resume_text = " ".join(
        [
            resume.summary or "",
            " ".join(resume.skills),
            " ".join(resume.experience),
            " ".join(resume.projects),
            " ".join(resume.education),
        ]
    )

    job_skills = normalize_terms(job.required_skills + job.preferred_skills)
    extracted_keywords = extract_keywords(job.raw_text)

    skill_overlap = overlap_score(resume.skills, job_skills)
    keyword_score = keyword_coverage_score(resume_text, job_skills + extracted_keywords)
    semantic_score = semantic_similarity_score(resume_text, job.raw_text)
    overall = weighted_score(skill_overlap, keyword_score, semantic_score)

    resume_text_lower = resume_text.lower()
    strengths = [skill for skill in job_skills if skill in resume_text_lower][:6]
    gaps = [skill for skill in job_skills if skill not in resume_text_lower][:6]

    fit_band = classify_fit_band(overall)
    reasoning = (
        f"{fit_band} based on weighted scoring across explicit skill overlap, keyword coverage, and semantic text similarity. "
        f"Matched {len(strengths)} of {len(job_skills)} listed role skills."
    )

    match = MatchScore(
        overall_score=overall,
        fit_band=fit_band,
        skill_overlap_score=skill_overlap,
        keyword_coverage_score=keyword_score,
        semantic_similarity_score=semantic_score,
        extracted_job_keywords=extracted_keywords,
        strengths=strengths,
        gaps=gaps,
        reasoning=reasoning,
    )

    tailoring, generation_mode, generation_note = build_tailoring_output(resume, job, strengths, gaps)
    tailoring.generation_mode = generation_mode
    tailoring.generation_note = generation_note
    return AnalysisResponse(match=match, tailoring=tailoring)


@app.post("/analyze", response_model=AnalysisResponse)
def analyze(resume: ResumeProfile, job: JobDescription):
    return analyze_resume_job(resume, job)


@app.post("/compare", response_model=ComparisonResponse)
def compare_roles(payload: ComparisonRequest):
    if not payload.jobs:
        raise HTTPException(status_code=400, detail="At least one job is required for comparison")

    scored_items: list[ComparisonItem] = []
    for job in payload.jobs:
        analysis = analyze_resume_job(payload.resume, job)
        scored_items.append(
            ComparisonItem(
                rank=0,
                title=job.title,
                company=job.company,
                source_id=job.source_id,
                overall_score=analysis.match.overall_score,
                fit_band=analysis.match.fit_band,
                strengths=analysis.match.strengths,
                gaps=analysis.match.gaps,
                reasoning=analysis.match.reasoning,
                analysis=analysis,
            )
        )

    ranked = sorted(scored_items, key=lambda item: item.overall_score, reverse=True)
    for index, item in enumerate(ranked, start=1):
        item.rank = index
    return ComparisonResponse(comparisons=ranked)
