from __future__ import annotations

import json
import os
from typing import Any

import httpx

from .schemas import JobDescription, ResumeProfile, TailoringOutput

DEFAULT_OPENAI_API_URL = "https://api.openai.com/v1/responses"
DEFAULT_MODEL = os.getenv("OPENAI_MODEL") or os.getenv("APPLYSENSE_LLM_MODEL") or "gpt-4.1-mini"
DEFAULT_TIMEOUT = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "45"))


class LLMUnavailable(Exception):
    pass


def openai_api_key() -> str | None:
    return os.getenv("OPENAI_API_KEY")


def openai_api_url() -> str:
    return os.getenv("OPENAI_BASE_URL", DEFAULT_OPENAI_API_URL)


def llm_enabled() -> bool:
    return bool(openai_api_key())


def build_prompt(resume: ResumeProfile, job: JobDescription, matched_skills: list[str], gaps: list[str]) -> str:
    return f"""
You are an expert AI career coach and resume tailoring assistant.

Your task is to produce grounded, recruiter-credible tailoring output for a candidate applying to a job.
Return valid JSON only with this exact schema:
{{
  \"resume_summary\": \"string\",
  \"rewritten_bullets\": [\"string\", \"string\", \"string\"],
  \"missing_keywords\": [\"string\"],
  \"interview_talking_points\": [\"string\", \"string\", \"string\"]
}}

Hard rules:
- Do not invent employers, responsibilities, metrics, tools, seniority, ownership, or outcomes.
- Do not claim the candidate has skills that are only listed as gaps.
- Rewrite bullets only from provided experience/project evidence.
- Keep the tone commercially credible but conservative.
- Prefer slightly plain and honest over polished but speculative.
- Missing keywords must come from the job description.
- Interview talking points must help the candidate explain real fit honestly.
- Do not output markdown.
- Do not output prose outside the JSON object.

Candidate profile:
{resume.model_dump_json(indent=2)}

Target role:
{job.model_dump_json(indent=2)}

Matched skills:
{json.dumps(matched_skills)}

Gaps:
{json.dumps(gaps)}
""".strip()


def _extract_text(response_json: dict[str, Any]) -> str:
    if "output_text" in response_json and response_json["output_text"]:
        return response_json["output_text"]

    parts: list[str] = []
    for item in response_json.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                parts.append(content["text"])
    return "\n".join(parts).strip()


def _coerce_tailoring_output(payload: dict[str, Any]) -> TailoringOutput:
    output = TailoringOutput(
        resume_summary=str(payload.get("resume_summary", "")).strip(),
        rewritten_bullets=[str(x).strip() for x in payload.get("rewritten_bullets", []) if str(x).strip()][:4],
        missing_keywords=[str(x).strip() for x in payload.get("missing_keywords", []) if str(x).strip()][:8],
        interview_talking_points=[str(x).strip() for x in payload.get("interview_talking_points", []) if str(x).strip()][:4],
    )
    if not output.resume_summary or not output.rewritten_bullets:
        raise LLMUnavailable("LLM returned incomplete tailoring output")
    return output


def generate_tailoring_with_openai(resume: ResumeProfile, job: JobDescription, matched_skills: list[str], gaps: list[str]) -> TailoringOutput:
    api_key = openai_api_key()
    if not api_key:
        raise LLMUnavailable("OPENAI_API_KEY is not set")

    prompt = build_prompt(resume, job, matched_skills, gaps)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": DEFAULT_MODEL,
        "input": prompt,
        "text": {"format": {"type": "json_object"}},
    }

    try:
        with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
            response = client.post(openai_api_url(), headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        raise LLMUnavailable(f"OpenAI request failed: {exc}") from exc

    raw_text = _extract_text(data)
    if not raw_text:
        raise LLMUnavailable("LLM returned empty output")

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise LLMUnavailable(f"LLM returned invalid JSON: {exc}") from exc

    return _coerce_tailoring_output(parsed)
