from app.scoring import (
    classify_fit_band,
    extract_keywords,
    keyword_coverage_score,
    overlap_score,
    semantic_similarity_score,
    weighted_score,
)


def test_overlap_score():
    assert overlap_score(["Python", "SQL"], ["Python", "Tableau"]) == 50.0


def test_keyword_coverage_score():
    score = keyword_coverage_score("python tableau statistics", ["Python", "Statistics"])
    assert score == 100.0


def test_weighted_score():
    assert weighted_score(80, 70, 60) == 71.5


def test_extract_keywords_contains_relevant_terms():
    kws = extract_keywords("Looking for Python, SQL, Tableau, statistics, and dashboarding experience")
    assert "python" in kws
    assert "sql" in kws


def test_semantic_similarity_score_is_nonzero_for_related_text():
    score = semantic_similarity_score(
        "Python SQL dashboarding statistics stakeholder communication",
        "Graduate analyst role requiring Python SQL statistics and dashboarding",
    )
    assert score > 20


def test_classify_fit_band():
    assert classify_fit_band(82) == "Strong fit"
    assert classify_fit_band(67) == "Promising fit"
    assert classify_fit_band(50) == "Partial fit"
    assert classify_fit_band(30) == "Stretch fit"
