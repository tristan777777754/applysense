from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SAVED_ANALYSES_PATH = DATA_DIR / "saved_analyses.json"
MAX_SAVED_ANALYSES = 12


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_saved_analyses() -> list[dict[str, Any]]:
    _ensure_data_dir()
    if not SAVED_ANALYSES_PATH.exists():
        return []

    try:
        raw = json.loads(SAVED_ANALYSES_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def persist_saved_analyses(items: list[dict[str, Any]]) -> None:
    _ensure_data_dir()
    SAVED_ANALYSES_PATH.write_text(json.dumps(items[:MAX_SAVED_ANALYSES], indent=2))


def save_analysis_record(
    result: dict[str, Any],
    role_name: str,
    company: str | None = None,
    candidate_context: dict[str, Any] | None = None,
    role_context: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    saved = load_saved_analyses()
    saved.insert(
        0,
        {
            "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "role": role_name or "Target Role",
            "company": company or "Unknown company",
            "score": result["match"]["overall_score"],
            "fit_band": result["match"]["fit_band"],
            "result": result,
            "candidate_context": candidate_context or {},
            "role_context": role_context or {},
        },
    )
    persist_saved_analyses(saved)
    return saved[:MAX_SAVED_ANALYSES]


def delete_saved_analysis(record_id: str) -> list[dict[str, Any]]:
    saved = [item for item in load_saved_analyses() if item.get("id") != record_id]
    persist_saved_analyses(saved)
    return saved
