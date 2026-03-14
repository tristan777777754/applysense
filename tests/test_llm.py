import httpx

from app.generation import build_tailoring_output
from app.llm import LLMUnavailable, generate_tailoring_with_openai, llm_enabled
from app.schemas import JobDescription, ResumeProfile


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


def test_llm_enabled_false_without_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert llm_enabled() is False


def test_generate_tailoring_with_openai_success(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "output_text": '{"resume_summary":"Strong summary","rewritten_bullets":["Bullet 1","Bullet 2"],"missing_keywords":["SQL"],"interview_talking_points":["Point 1"]}'
            }

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("app.llm.httpx.Client", FakeClient)

    output = generate_tailoring_with_openai(sample_resume(), sample_job(), ["python"], ["sql"])
    assert output.resume_summary == "Strong summary"
    assert output.rewritten_bullets[0] == "Bullet 1"


def test_generate_tailoring_with_openai_fails_on_bad_json(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"output_text": "not json"}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("app.llm.httpx.Client", FakeClient)

    try:
        generate_tailoring_with_openai(sample_resume(), sample_job(), ["python"], ["sql"])
        assert False, "Expected LLMUnavailable"
    except LLMUnavailable:
        assert True


def test_generate_tailoring_with_openai_fails_on_http_error(monkeypatch):
    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, *args, **kwargs):
            raise httpx.ConnectError("boom")

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("app.llm.httpx.Client", FakeClient)

    try:
        generate_tailoring_with_openai(sample_resume(), sample_job(), ["python"], ["sql"])
        assert False, "Expected LLMUnavailable"
    except LLMUnavailable:
        assert True


def test_build_tailoring_output_returns_fallback_reason_without_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _, mode, reason = build_tailoring_output(sample_resume(), sample_job(), ["python"], ["sql"])
    assert mode == "fallback"
    assert reason == "OPENAI_API_KEY not set"
