from __future__ import annotations

import math
import re
from collections import Counter
from typing import Iterable

STOPWORDS = {
    "and", "or", "the", "a", "an", "to", "for", "of", "in", "on", "with", "using", "build",
    "built", "support", "supporting", "responsibilities", "required", "preferred", "role", "candidate",
    "experience", "skills", "skill", "work", "team", "ability", "strong", "good", "data", "job",
    "description", "analysis", "analyst", "graduate", "you", "your", "their", "our", "from", "into",
    "across", "will", "this", "that", "have", "has", "had", "are", "is", "be", "as", "at",
}


TECH_KEYWORDS = {
    "python", "sql", "tableau", "power bi", "excel", "statistics", "machine learning", "dashboarding",
    "a/b testing", "ab testing", "stakeholder communication", "pandas", "numpy", "scikit-learn", "aws",
    "gcp", "azure", "spark", "dbt", "airflow", "git", "finance", "forecasting", "etl", "nlp",
}


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def normalize_terms(items: Iterable[str]) -> list[str]:
    return sorted({normalize_text(item) for item in items if item and normalize_text(item)})


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9+/.-]+", text.lower())


def extract_keywords(text: str, top_k: int = 12) -> list[str]:
    text_norm = normalize_text(text)
    found_phrases = [kw for kw in TECH_KEYWORDS if kw in text_norm]

    token_counts = Counter(tok for tok in tokenize(text_norm) if tok not in STOPWORDS and len(tok) > 2)
    common_tokens = [token for token, _ in token_counts.most_common(top_k * 2)]

    merged = []
    for item in found_phrases + common_tokens:
        if item not in merged:
            merged.append(item)
    return merged[:top_k]


def overlap_score(resume_skills: list[str], job_skills: list[str]) -> float:
    resume = set(normalize_terms(resume_skills))
    job = set(normalize_terms(job_skills))
    if not job:
        return 0.0
    return round(len(resume & job) / len(job) * 100, 2)


def keyword_coverage_score(resume_text: str, keywords: list[str]) -> float:
    keywords = normalize_terms(keywords)
    if not keywords:
        return 0.0
    resume_text = normalize_text(resume_text)
    hits = sum(1 for kw in keywords if kw in resume_text)
    return round(hits / len(keywords) * 100, 2)


def jaccard_similarity(resume_text: str, jd_text: str) -> float:
    resume_tokens = {t for t in tokenize(resume_text) if t not in STOPWORDS}
    jd_tokens = {t for t in tokenize(jd_text) if t not in STOPWORDS}
    if not resume_tokens or not jd_tokens:
        return 0.0
    return len(resume_tokens & jd_tokens) / len(resume_tokens | jd_tokens)


def cosine_similarity_like(resume_text: str, jd_text: str) -> float:
    resume_counts = Counter(t for t in tokenize(resume_text) if t not in STOPWORDS)
    jd_counts = Counter(t for t in tokenize(jd_text) if t not in STOPWORDS)
    terms = set(resume_counts) | set(jd_counts)
    if not terms:
        return 0.0

    dot = sum(resume_counts[t] * jd_counts[t] for t in terms)
    resume_norm = math.sqrt(sum(v * v for v in resume_counts.values()))
    jd_norm = math.sqrt(sum(v * v for v in jd_counts.values()))
    if resume_norm == 0 or jd_norm == 0:
        return 0.0
    return dot / (resume_norm * jd_norm)


def semantic_similarity_score(resume_text: str, jd_text: str) -> float:
    jaccard = jaccard_similarity(resume_text, jd_text)
    cosine = cosine_similarity_like(resume_text, jd_text)
    score = (0.45 * jaccard + 0.55 * cosine) * 100
    return round(score, 2)


def weighted_score(skill_overlap: float, keyword_coverage: float, semantic_similarity: float) -> float:
    score = 0.45 * skill_overlap + 0.25 * keyword_coverage + 0.30 * semantic_similarity
    return round(score, 2)


def classify_fit_band(score: float) -> str:
    if score >= 80:
        return "Strong fit"
    if score >= 65:
        return "Promising fit"
    if score >= 45:
        return "Partial fit"
    return "Stretch fit"
