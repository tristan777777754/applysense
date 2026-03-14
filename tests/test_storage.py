from app.storage import delete_saved_analysis, load_saved_analyses, persist_saved_analyses, save_analysis_record


SAMPLE_RESULT = {
    "match": {
        "overall_score": 74.5,
        "fit_band": "Promising fit",
    },
    "tailoring": {
        "resume_summary": "Test summary",
    },
}


def test_save_and_delete_analysis_record(tmp_path, monkeypatch):
    fake_path = tmp_path / "saved_analyses.json"
    monkeypatch.setattr("app.storage.SAVED_ANALYSES_PATH", fake_path)
    monkeypatch.setattr("app.storage.DATA_DIR", tmp_path)

    saved = save_analysis_record(
        SAMPLE_RESULT,
        "Data Analyst",
        "Example Co",
        candidate_context={"summary": "Candidate A"},
        role_context={"title": "Data Analyst"},
    )
    assert len(saved) == 1
    assert saved[0]["role"] == "Data Analyst"
    assert saved[0]["company"] == "Example Co"
    assert saved[0]["candidate_context"]["summary"] == "Candidate A"

    loaded = load_saved_analyses()
    assert len(loaded) == 1
    assert loaded[0]["fit_band"] == "Promising fit"
    assert loaded[0]["role_context"]["title"] == "Data Analyst"

    remaining = delete_saved_analysis(loaded[0]["id"])
    assert remaining == []
    assert load_saved_analyses() == []


def test_persist_saved_analyses_handles_nonexistent_file(tmp_path, monkeypatch):
    fake_path = tmp_path / "saved_analyses.json"
    monkeypatch.setattr("app.storage.SAVED_ANALYSES_PATH", fake_path)
    monkeypatch.setattr("app.storage.DATA_DIR", tmp_path)

    persist_saved_analyses([{"role": "Role A"}])
    loaded = load_saved_analyses()
    assert loaded == [{"role": "Role A"}]
