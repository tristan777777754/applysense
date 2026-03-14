from __future__ import annotations

import html
import json
import re
from html.parser import HTMLParser
from typing import Any

import httpx
from pypdf import PdfReader

from .schemas import JobDescription, ResumeProfile

KNOWN_SKILLS = [
    "Python", "SQL", "Tableau", "Power BI", "Excel", "Statistics", "Machine Learning", "Pandas",
    "NumPy", "scikit-learn", "AWS", "GCP", "Azure", "Git", "Dashboarding", "A/B Testing",
    "Stakeholder Communication", "ETL", "Finance", "Forecasting", "dbt", "Airflow", "NLP",
]


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._ignored_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "noscript"}:
            self._ignored_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._ignored_depth > 0:
            self._ignored_depth -= 1
        if tag in {"p", "div", "section", "article", "br", "li", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._ignored_depth == 0 and data.strip():
            self.parts.append(data.strip())
            self.parts.append(" ")

    def get_text(self) -> str:
        return "".join(self.parts)


def _normalise_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _split_sentences(text: str) -> list[str]:
    return [s.strip(" -•\n\t") for s in re.split(r"[\n\.]+", text) if s.strip()]


def _extract_skills(text: str) -> list[str]:
    lower = text.lower()
    found = []
    for skill in KNOWN_SKILLS:
        if skill.lower() in lower and skill not in found:
            found.append(skill)
    return found


def extract_text_from_html(html_text: str) -> str:
    extractor = _HTMLTextExtractor()
    extractor.feed(html_text)
    text = html.unescape(extractor.get_text())
    text = re.sub(r"https?://\S+", " ", text)
    return _normalise_whitespace(text)


def fetch_job_text_from_url(url: str, timeout: float = 10.0) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; ApplySense/0.1; +https://local.demo)",
    }
    response = httpx.get(url, headers=headers, follow_redirects=True, timeout=timeout)
    response.raise_for_status()

    content_type = response.headers.get("content-type", "")
    if "text/html" in content_type:
        return extract_text_from_html(response.text)
    return _normalise_whitespace(response.text)


def parse_resume_text(text: str) -> ResumeProfile:
    text = _normalise_whitespace(text)
    sentences = _split_sentences(text)
    skills = _extract_skills(text)
    summary = sentences[0] if sentences else ""
    experience = [s for s in sentences[1:5] if len(s) > 20][:4]
    projects = [s for s in sentences[5:8] if len(s) > 20][:3]
    education = [s for s in sentences if any(word in s.lower() for word in ["bachelor", "master", "university", "degree"])][:2]
    return ResumeProfile(
        summary=summary,
        skills=skills,
        experience=experience,
        projects=projects,
        education=education,
    )


def parse_resume_upload(file_name: str, data: bytes) -> ResumeProfile:
    if file_name.lower().endswith(".json"):
        raw = json.loads(data.decode("utf-8"))
        return ResumeProfile(**raw)
    if file_name.lower().endswith(".pdf"):
        import io

        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return parse_resume_text(text)
    text = data.decode("utf-8", errors="ignore")
    return parse_resume_text(text)


def parse_job_text(text: str) -> JobDescription:
    cleaned = _normalise_whitespace(text)
    sentences = _split_sentences(text)
    title = sentences[0][:80] if sentences else "Target Role"
    company = None
    company_match = re.search(r"company\s*[:\-]\s*([^\.\n]+)", text, re.IGNORECASE)
    if company_match:
        company = company_match.group(1).strip()

    skills = _extract_skills(text)
    responsibilities = [s for s in sentences[1:6] if len(s) > 20][:4]
    required_skills = skills[: min(5, len(skills))]
    preferred_skills = skills[min(5, len(skills)) : min(8, len(skills))]
    return JobDescription(
        title=title,
        company=company,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        responsibilities=responsibilities,
        raw_text=cleaned,
    )


def export_report_text(result: dict[str, Any]) -> str:
    match = result["match"]
    tailoring = result["tailoring"]
    lines = [
        "ApplySense Report",
        "=" * 40,
        f"Overall fit: {match['overall_score']} ({match['fit_band']})",
        f"Tailoring generation mode: {tailoring.get('generation_mode', 'unknown')}",
        f"Tailoring generation note: {tailoring.get('generation_note', 'none')}",
        f"Skill overlap: {match['skill_overlap_score']}",
        f"Keyword coverage: {match['keyword_coverage_score']}",
        f"Semantic similarity: {match['semantic_similarity_score']}",
        "",
        "Reasoning:",
        match["reasoning"],
        "",
        "Strengths:",
        *[f"- {x}" for x in match["strengths"]],
        "",
        "Gaps:",
        *[f"- {x}" for x in match["gaps"]],
        "",
        "Suggested Summary:",
        tailoring["resume_summary"],
        "",
        "Rewritten Bullets:",
        *[f"- {x}" for x in tailoring["rewritten_bullets"]],
        "",
        "Interview Talking Points:",
        *[f"- {x}" for x in tailoring["interview_talking_points"]],
    ]
    return "\n".join(lines)
