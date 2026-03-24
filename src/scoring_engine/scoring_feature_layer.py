"""
Scoring feature layer.

Migration note:
- This module introduces a lightweight normalization + snapshot boundary
  between extraction/validation and scoring.
- Scoring math is intentionally unchanged.
"""

from __future__ import annotations

import json
import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

SCORING_VERSION = "score-v1"
DEFAULT_MODEL_VERSION = "unknown"
DEFAULT_EXTRACTION_VERSION = "unknown"


def _to_float(value):
    if value in [None, "", "null"]:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_numeric(value, *, min_value=None, max_value=None):
    parsed = _to_float(value)
    if parsed is None:
        return {"value": None, "state": "unknown", "confidence": 0.0}

    adjusted = parsed
    confidence = 1.0

    if min_value is not None and adjusted < min_value:
        adjusted = min_value
        confidence = 0.6

    if max_value is not None and adjusted > max_value:
        adjusted = max_value
        confidence = min(confidence, 0.6)

    return {"value": adjusted, "state": "observed", "confidence": confidence}


def _normalize_text(value):
    if value in [None, "", "null"]:
        return {"value": None, "state": "unknown", "confidence": 0.0}

    normalized = str(value).strip()
    if not normalized:
        return {"value": None, "state": "unknown", "confidence": 0.0}

    return {"value": normalized, "state": "observed", "confidence": 1.0}


def _normalize_naac(value):
    text = _normalize_text(value)
    if text["state"] == "unknown":
        return text

    canonical = text["value"].upper().split("(")[0].strip()
    return {
        "value": canonical,
        "state": "observed",
        "confidence": 1.0,
    }


def build_normalized_scoring_payload(data: dict) -> dict:
    base = deepcopy(data)

    profile = base.setdefault("institution_profile", {})
    financial = base.setdefault("financial_profile", {})
    outcome = base.setdefault("outcome_strength", {})

    placement = _normalize_numeric(
        outcome.get("placement_rate_overall"),
        min_value=0.0,
        max_value=100.0,
    )
    salary = _normalize_numeric(
        outcome.get("median_salary_overall"),
        min_value=0.0,
    )
    revenue = _normalize_numeric(
        financial.get("revenue"),
        min_value=0.0,
    )
    margins = _normalize_numeric(
        financial.get("margins"),
        min_value=0.0,
        max_value=100.0,
    )
    intake = _normalize_numeric(
        profile.get("sanctioned_intake_total"),
        min_value=0.0,
    )
    naac = _normalize_naac(profile.get("naac_grade"))
    city = _normalize_text(profile.get("city"))

    # Scoring consumes normalized values only.
    outcome["placement_rate_overall"] = placement["value"]
    outcome["median_salary_overall"] = salary["value"]
    financial["revenue"] = revenue["value"]
    financial["margins"] = margins["value"]
    profile["sanctioned_intake_total"] = intake["value"]
    profile["naac_grade"] = naac["value"]
    profile["city"] = city["value"]

    normalized_features = {
        "placement_rate_overall": placement,
        "median_salary_overall": salary,
        "revenue": revenue,
        "margins": margins,
        "sanctioned_intake_total": intake,
        "naac_grade": naac,
        "city": city,
    }

    base["_normalized_features"] = normalized_features

    metadata = {
        "extraction_version": (
            data.get("_meta", {}).get("extraction_version")
            if isinstance(data.get("_meta"), dict)
            else None
        ) or DEFAULT_EXTRACTION_VERSION,
        "scoring_version": SCORING_VERSION,
        "model_version": os.getenv("EICH_MODEL_VERSION", DEFAULT_MODEL_VERSION),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    snapshot = {
        "snapshot_id": str(uuid4()),
        "institution_name": profile.get("institution_name"),
        "city": profile.get("city"),
        "metadata": metadata,
        "features": normalized_features,
    }

    return {
        "normalized_data": base,
        "snapshot": snapshot,
    }


def persist_feature_snapshot(snapshot: dict) -> str | None:
    try:
        root = Path("data/cache/feature_snapshots")
        root.mkdir(parents=True, exist_ok=True)

        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        institution = (snapshot.get("institution_name") or "unknown").strip().lower().replace(" ", "_")
        city = (snapshot.get("city") or "unknown").strip().lower().replace(" ", "_")
        file_name = f"{institution}_{city}_{ts}.json"

        path = root / file_name
        with open(path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)

        return str(path)
    except Exception:
        return None
