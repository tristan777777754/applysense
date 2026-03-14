from __future__ import annotations

from .llm import LLMUnavailable, generate_tailoring_with_openai, llm_enabled
from .schemas import JobDescription, ResumeProfile, TailoringOutput
from .scoring import extract_keywords, normalize_text


def build_resume_summary(resume: ResumeProfile, job: JobDescription, matched_skills: list[str]) -> str:
    title = job.title.lower()
    focus = ", ".join(matched_skills[:3]) if matched_skills else "analytics and problem-solving"
    return (
        f"Candidate with hands-on experience in {focus}, aligned to {title} requirements and able to translate technical work into business-facing outcomes."
    )


def build_rewritten_bullets(resume: ResumeProfile, job: JobDescription, gaps: list[str]) -> list[str]:
    source_lines = resume.experience + resume.projects
    bullets = []
    for line in source_lines[:3]:
        clean = line.strip().rstrip(".")
        if clean:
            bullets.append(
                f"Delivered {clean[0].lower() + clean[1:]}, with emphasis on measurable analysis, stakeholder communication, and role-relevant execution."
            )

    if len(bullets) < 3:
        bullets.append("Built repeatable workflows to analyse datasets, surface insights, and communicate recommendations clearly.")
    if len(bullets) < 3:
        bullets.append("Applied Python-based data tooling to structure messy inputs, improve reporting quality, and support decision-making.")
    if gaps:
        bullets.append(f"Would strengthen fit further by demonstrating exposure to {', '.join(gaps[:2])} in future project write-ups.")
    return bullets[:4]


def build_interview_points(resume: ResumeProfile, job: JobDescription, matched_skills: list[str], gaps: list[str]) -> list[str]:
    points = []
    if matched_skills:
        points.append(f"Show how your experience with {', '.join(matched_skills[:3])} maps directly to the role's core requirements.")
    points.append("Walk through one project end-to-end: problem, approach, tools used, result, and business impact.")
    if gaps:
        points.append(f"Be ready to address gaps around {', '.join(gaps[:2])} and explain how you would ramp up quickly.")
    return points[:3]


def deterministic_missing_keywords(resume: ResumeProfile, job: JobDescription) -> list[str]:
    return [
        kw
        for kw in extract_keywords(job.raw_text)
        if normalize_text(kw)
        not in normalize_text(" ".join(resume.skills + resume.experience + resume.projects + [resume.summary or ""]))
    ][:6]


def build_tailoring_output_fallback(resume: ResumeProfile, job: JobDescription, matched_skills: list[str], gaps: list[str]) -> TailoringOutput:
    missing_keywords = deterministic_missing_keywords(resume, job)
    return TailoringOutput(
        resume_summary=build_resume_summary(resume, job, matched_skills),
        rewritten_bullets=build_rewritten_bullets(resume, job, gaps),
        missing_keywords=missing_keywords or gaps,
        interview_talking_points=build_interview_points(resume, job, matched_skills, gaps),
    )


def sanitize_llm_tailoring_output(
    llm_output: TailoringOutput,
    resume: ResumeProfile,
    job: JobDescription,
    matched_skills: list[str],
    gaps: list[str],
) -> TailoringOutput:
    fallback = build_tailoring_output_fallback(resume, job, matched_skills, gaps)
    deterministic_keywords = deterministic_missing_keywords(resume, job) or gaps

    summary = llm_output.resume_summary.strip() or fallback.resume_summary

    rewritten_bullets = [bullet.strip() for bullet in llm_output.rewritten_bullets if bullet.strip()]
    if not rewritten_bullets:
        rewritten_bullets = fallback.rewritten_bullets

    interview_points = [point.strip() for point in llm_output.interview_talking_points if point.strip()]
    if not interview_points:
        interview_points = fallback.interview_talking_points

    return TailoringOutput(
        resume_summary=summary,
        rewritten_bullets=rewritten_bullets[:4],
        missing_keywords=deterministic_keywords[:6],
        interview_talking_points=interview_points[:4],
    )


def build_tailoring_output(resume: ResumeProfile, job: JobDescription, matched_skills: list[str], gaps: list[str]) -> tuple[TailoringOutput, str, str | None]:
    if llm_enabled():
        try:
            output = generate_tailoring_with_openai(resume, job, matched_skills, gaps)
            return sanitize_llm_tailoring_output(output, resume, job, matched_skills, gaps), "openai", None
        except LLMUnavailable as exc:
            fallback = build_tailoring_output_fallback(resume, job, matched_skills, gaps)
            return fallback, "fallback", str(exc)
    return build_tailoring_output_fallback(resume, job, matched_skills, gaps), "fallback", "OPENAI_API_KEY not set"
