"""
EICH SYSTEM
STEP 3.5 - Entity Disambiguation

Purpose
-------
Verify that the institution identified in Step-3 is the correct entity.

The verification uses deterministic signals instead of relying on
AI judgement.
"""

import re
from typing import Dict, List, Optional


def normalize_text(value: Optional[str]) -> str:
    if not value:
        return ""

    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(value).lower())).strip()


def normalize_institution_name(value: Optional[str]) -> str:
    normalized = normalize_text(value)
    tokens = [
        token for token in normalized.split()
        if token not in {"the", "and", "of", "at", "for"}
    ]
    return " ".join(tokens)


def normalize_city(value: Optional[str]) -> str:
    return normalize_text(value)


def coerce_year(value) -> Optional[int]:
    if value in [None, "", "null"]:
        return None

    try:
        year = int(float(value))
    except (TypeError, ValueError):
        return None

    if 1000 <= year <= 3000:
        return year

    return None


def compute_verification_score(identifier_output: Dict, input_city: str) -> int:
    """
    Compute the verification score using deterministic signals.
    """

    score = 0

    website = identifier_output.get("website")
    verification_sources: List[str] = identifier_output.get("verification_sources", [])
    affiliating_university = identifier_output.get("affiliating_university")
    identified_city = identifier_output.get("city")

    if website:
        score += 30

    regulators = {"UGC", "AICTE", "NAAC"}
    normalized_sources = {str(source).strip().upper() for source in verification_sources}

    if normalized_sources & regulators:
        score += 25

    if affiliating_university:
        score += 25

    if identified_city and input_city:
        if normalize_city(identified_city) == normalize_city(input_city):
            score += 20

    return score


def determine_verification_status(score: int) -> str:
    """
    Determine the verification status based on the score.
    """

    if score >= 70:
        return "verified"
    if score >= 50:
        return "review_required"
    return "rejected"


def prepare_candidate(candidate: Dict, input_city: str) -> Dict:
    prepared = dict(candidate)
    prepared["verification_sources"] = candidate.get("verification_sources", []) or []
    prepared["year_of_establishment"] = coerce_year(
        candidate.get("year_of_establishment")
    )
    prepared["verification_score"] = compute_verification_score(prepared, input_city)
    return prepared


def matches_requested_entity(candidate: Dict, reference_name: str, input_city: str) -> bool:
    return (
        normalize_institution_name(candidate.get("official_name")) == normalize_institution_name(reference_name)
        and normalize_city(candidate.get("city")) == normalize_city(input_city)
    )


def merge_selected_candidate(identifier_output: Dict, selected_candidate: Dict) -> Dict:
    merged = dict(identifier_output)

    for field in [
        "official_name",
        "city",
        "state",
        "website",
        "affiliating_university",
        "year_of_establishment",
        "verification_sources",
    ]:
        if field in selected_candidate:
            merged[field] = selected_candidate.get(field)

    return merged


def select_best_candidate(identifier_output: Dict, input_city: str) -> Optional[Dict]:
    candidates = identifier_output.get("disambiguation_candidates", [])
    if not isinstance(candidates, list) or not candidates:
        return None

    reference_name = (
        identifier_output.get("official_name")
        or identifier_output.get("institution_name")
        or ""
    )

    prepared_candidates = [
        prepare_candidate(candidate, input_city)
        for candidate in candidates
        if isinstance(candidate, dict)
    ]

    matching_candidates = [
        candidate for candidate in prepared_candidates
        if matches_requested_entity(candidate, reference_name, input_city)
    ]

    if not matching_candidates:
        return None

    candidates_with_year = [
        candidate for candidate in matching_candidates
        if candidate.get("year_of_establishment") is not None
    ]

    if candidates_with_year:
        oldest_year = min(candidate["year_of_establishment"] for candidate in candidates_with_year)
        oldest_candidates = [
            candidate for candidate in candidates_with_year
            if candidate["year_of_establishment"] == oldest_year
        ]
        return max(
            oldest_candidates,
            key=lambda candidate: (
                candidate.get("verification_score", 0),
                normalize_institution_name(candidate.get("official_name")),
                normalize_city(candidate.get("city")),
                candidate.get("website") or "",
            ),
        )

    return max(
        matching_candidates,
        key=lambda candidate: (
            candidate.get("verification_score", 0),
            normalize_institution_name(candidate.get("official_name")),
            normalize_city(candidate.get("city")),
            candidate.get("website") or "",
        ),
    )


def disambiguate_entity(identifier_output: Dict, input_city: str, debug=False) -> Dict:
    """
    Perform full entity verification.
    """

    selected_candidate = select_best_candidate(identifier_output, input_city)

    if selected_candidate is not None:
        identifier_output = merge_selected_candidate(identifier_output, selected_candidate)

        if debug:
            print(
                "[DISAMBIGUATOR] Selected candidate:",
                {
                    "official_name": selected_candidate.get("official_name"),
                    "city": selected_candidate.get("city"),
                    "year_of_establishment": selected_candidate.get("year_of_establishment"),
                    "verification_score": selected_candidate.get("verification_score"),
                },
            )

    score = compute_verification_score(identifier_output, input_city)
    status = determine_verification_status(score)

    identifier_output["year_of_establishment"] = coerce_year(
        identifier_output.get("year_of_establishment")
    )
    identifier_output["confidence_score"] = score
    identifier_output["verification_status"] = status

    return identifier_output


if __name__ == "__main__":
    sample_identifier_output = {
        "official_name": "St Joseph's College",
        "website": "https://example.edu",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "country": "India",
        "affiliating_university": "University of Madras",
        "confidence_score": None,
        "verification_status": None,
        "verification_sources": ["Website", "NAAC"],
        "disambiguation_candidates": [],
    }

    result = disambiguate_entity(sample_identifier_output, "Chennai")

    print(result)
