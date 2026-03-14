from app.generation import build_tailoring_output, sanitize_llm_tailoring_output
from app.schemas import JobDescription, ResumeProfile, TailoringOutput


def sample_resume() -> ResumeProfile:
    return ResumeProfile(
        summary="Data science graduate with Python and Tableau experience.",
        skills=["Python", "Tableau", "Statistics"],
        experience=["Built dashboards and analysed datasets."],
        projects=["Created machine learning models."],
        education=["Master of Data Science"],
    )


def sample_job() -> JobDescription:
    return JobDescription(
        title="Graduate Data Analyst",
        company="Example Analytics",
        required_skills=["Python", "SQL", "Tableau"],
        preferred_skills=["machine learning"],
        responsibilities=["analyse datasets"],
        raw_text="Graduate Data Analyst role requiring Python, SQL, Tableau, machine learning, and communication.",
    )


def test_build_tailoring_output_returns_fallback_or_llm_mode():
    tailoring, mode, reason = build_tailoring_output(sample_resume(), sample_job(), ["python", "tableau"], ["sql"])
    assert mode in {"fallback", "openai"}
    assert tailoring.resume_summary
    assert len(tailoring.rewritten_bullets) >= 1
    if mode == "fallback":
        assert reason is not None


def test_sanitize_llm_tailoring_output_keeps_deterministic_keywords():
    output = TailoringOutput(
        resume_summary="Better summary",
        rewritten_bullets=["Bullet 1"],
        missing_keywords=["InventedKeyword"],
        interview_talking_points=["Point 1"],
    )
    sanitized = sanitize_llm_tailoring_output(output, sample_resume(), sample_job(), ["python"], ["sql"])
    assert "sql" in [x.lower() for x in sanitized.missing_keywords]
    assert "inventedkeyword" not in [x.lower() for x in sanitized.missing_keywords]
