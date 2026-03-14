from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "AI Job Copilot API is running."


def test_parse_job_url(monkeypatch):
    monkeypatch.setattr(
        "app.main.fetch_job_text_from_url",
        lambda url: "Graduate Data Analyst. Company: Example Analytics. Need Python, SQL, Tableau and statistics.",
    )
    response = client.get("/parse-job-url", params={"url": "https://example.com/job"})
    assert response.status_code == 200
    body = response.json()
    assert body["title"].startswith("Graduate Data Analyst")
    assert "Python" in body["required_skills"] or "Python" in body["preferred_skills"]


def test_compare_roles_ranks_best_fit_first():
    payload = {
        "resume": {
            "summary": "Data science graduate with Python, SQL, Tableau, statistics and dashboarding experience.",
            "skills": ["Python", "SQL", "Tableau", "Statistics", "Dashboarding"],
            "experience": ["Built dashboards and analytics workflows for business reporting."],
            "projects": ["Created Python-based data analysis tools."],
            "education": ["Master of Data Science"],
        },
        "jobs": [
            {
                "title": "Graduate Data Analyst",
                "company": "Strong Match Co",
                "source_id": "role-1",
                "required_skills": ["Python", "SQL", "Tableau", "Statistics"],
                "preferred_skills": ["Dashboarding"],
                "responsibilities": ["Analyse datasets and build reporting"],
                "raw_text": "Graduate Data Analyst. Python SQL Tableau Statistics Dashboarding.",
            },
            {
                "title": "Cloud Support Associate",
                "company": "Weak Match Co",
                "source_id": "role-2",
                "required_skills": ["AWS", "Azure", "GCP"],
                "preferred_skills": ["ETL"],
                "responsibilities": ["Support cloud infrastructure"],
                "raw_text": "Cloud Support Associate. AWS Azure GCP ETL.",
            },
        ],
    }
    response = client.post("/compare", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert len(body["comparisons"]) == 2
    assert body["comparisons"][0]["rank"] == 1
    assert body["comparisons"][0]["title"] == "Graduate Data Analyst"
    assert body["comparisons"][0]["source_id"] == "role-1"
    assert body["comparisons"][0]["overall_score"] >= body["comparisons"][1]["overall_score"]


def test_analyze():
    payload = {
        "resume": {
            "name": "Ny",
            "summary": "Data science graduate with Python, statistics, finance, and dashboarding experience.",
            "skills": ["Python", "Pandas", "NumPy", "Tableau", "Statistics", "Git"],
            "experience": [
                "Built analytics workflows for financial datasets.",
                "Created dashboards and communicated findings to stakeholders.",
            ],
            "projects": [
                "Developed machine learning models for prediction tasks.",
                "Performed data cleaning, feature engineering, and reporting.",
            ],
            "education": ["Master of Data Science", "Bachelor of Finance"],
        },
        "job": {
            "title": "Graduate Data Analyst",
            "company": "Example Analytics",
            "required_skills": ["Python", "SQL", "Tableau", "statistics", "stakeholder communication"],
            "preferred_skills": ["machine learning", "dashboarding", "A/B testing"],
            "responsibilities": [
                "analyse datasets",
                "build reports",
                "support decision-making",
                "communicate insights to stakeholders",
            ],
            "raw_text": "Graduate Data Analyst. Required skills: Python, SQL, Tableau, statistics, stakeholder communication. Preferred skills: machine learning, dashboarding, A/B testing. Responsibilities: analyse datasets, build reports, support decision-making, communicate insights to stakeholders.",
        },
    }

    response = client.post("/analyze", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert "match" in body
    assert "tailoring" in body
    assert body["match"]["overall_score"] >= 0
    assert "fit_band" in body["match"]
    assert isinstance(body["match"]["extracted_job_keywords"], list)
