from src.reporting_engine.report_builder import build_report
from src.scoring_engine.eich_scoring_engine import compute_final_score
from src.ai_engine.entity_disambiguator import disambiguate_entity
from src.ai_engine.json_repair import repair_and_parse
from src.validation.validator import validate_data
import json


def test_outcome_fallback_when_salary_missing():
    data = {
        "institution_profile": {
            "institution_name": "Example Institute",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "country": "India",
            "naac_grade": "A+",
            "sanctioned_intake_total": 1800,
        },
        "governing_body": {},
        "financial_profile": {
            "revenue": None,
            "margins": None,
        },
        "outcome_strength": {
            "placement_rate_overall": 76.76,
            "median_salary_overall": None,
            "top_recruiters": ["TCS", "Infosys", "Accenture"],
        },
    }

    validated = validate_data(data)
    score_data = compute_final_score(validated)
    report = build_report(validated, score_data)

    assert score_data["outcome_strength_score"] > 40
    assert score_data["outcome_source"] == "inferred"
    assert report["outcome_strength"]["median_salary_lpa"] > 0
    assert report["quality_warnings"]
    assert any("median salary is missing" in warning for warning in report["quality_warnings"])


def _identifier_payload(candidates: list[dict]) -> dict:
    return {
        "official_name": "Loyola College",
        "website": "https://top-level.example.edu",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "country": "India",
        "affiliating_university": None,
        "year_of_establishment": None,
        "confidence_score": None,
        "verification_status": None,
        "verification_sources": [],
        "disambiguation_candidates": candidates,
    }


def test_same_name_same_city_different_years_picks_oldest():
    result = disambiguate_entity(
        _identifier_payload(
            [
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://newer.example.edu",
                    "affiliating_university": "University of Madras",
                    "year_of_establishment": 1975,
                    "verification_sources": ["NAAC"],
                },
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://older.example.edu",
                    "affiliating_university": None,
                    "year_of_establishment": 1925,
                    "verification_sources": [],
                },
            ]
        ),
        "Chennai",
    )

    assert result["year_of_establishment"] == 1925
    assert result["website"] == "https://older.example.edu"


def test_same_name_same_city_one_missing_year_picks_available_year():
    result = disambiguate_entity(
        _identifier_payload(
            [
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://missing-year.example.edu",
                    "affiliating_university": "University of Madras",
                    "year_of_establishment": None,
                    "verification_sources": ["UGC", "NAAC"],
                },
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://available-year.example.edu",
                    "affiliating_university": None,
                    "year_of_establishment": 1925,
                    "verification_sources": [],
                },
            ]
        ),
        "Chennai",
    )

    assert result["year_of_establishment"] == 1925
    assert result["website"] == "https://available-year.example.edu"


def test_same_name_same_city_tie_year_picks_higher_verification_score():
    result = disambiguate_entity(
        _identifier_payload(
            [
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": None,
                    "affiliating_university": None,
                    "year_of_establishment": 1925,
                    "verification_sources": [],
                },
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://verified.example.edu",
                    "affiliating_university": "University of Madras",
                    "year_of_establishment": 1925,
                    "verification_sources": ["UGC", "NAAC"],
                },
            ]
        ),
        "Chennai",
    )

    assert result["year_of_establishment"] == 1925
    assert result["website"] == "https://verified.example.edu"
    assert result["affiliating_university"] == "University of Madras"


def test_no_candidate_year_keeps_existing_score_based_fallback_behavior():
    result = disambiguate_entity(
        _identifier_payload(
            [
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": None,
                    "affiliating_university": None,
                    "year_of_establishment": None,
                    "verification_sources": [],
                },
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://high-score.example.edu",
                    "affiliating_university": "University of Madras",
                    "year_of_establishment": None,
                    "verification_sources": ["UGC", "NAAC"],
                },
            ]
        ),
        "Chennai",
    )

    assert result["year_of_establishment"] is None
    assert result["website"] == "https://high-score.example.edu"
    assert result["affiliating_university"] == "University of Madras"


def test_report_institution_profile_year_populated_when_any_valid_candidate_year_exists():
    selected_identity = disambiguate_entity(
        _identifier_payload(
            [
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://older.example.edu",
                    "affiliating_university": "University of Madras",
                    "year_of_establishment": 1925,
                    "verification_sources": ["NAAC"],
                },
                {
                    "official_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "website": "https://newer.example.edu",
                    "affiliating_university": "University of Madras",
                    "year_of_establishment": 1975,
                    "verification_sources": ["UGC", "NAAC"],
                },
            ]
        ),
        "Chennai",
    )

    ai_response = {
        "identity_overlay": json.dumps(
            {
                "institution_profile": {
                    "institution_name": selected_identity["official_name"],
                    "city": selected_identity["city"],
                    "state": selected_identity["state"],
                    "country": selected_identity["country"],
                    "website": selected_identity["website"],
                    "affiliating_university": selected_identity["affiliating_university"],
                    "year_of_establishment": selected_identity["year_of_establishment"],
                }
            }
        ),
        "core": json.dumps(
            {
                "institution_profile": {
                    "institution_name": "Loyola College",
                    "city": "Chennai",
                    "state": "Tamil Nadu",
                    "country": "India",
                    "website": "https://older.example.edu",
                    "naac_grade": "A++",
                    "affiliating_university": "University of Madras",
                    "sanctioned_intake_total": 1800,
                },
                "governing_body": {},
            }
        ),
        "performance": json.dumps(
            {
                "financial_profile": {},
                "outcome_strength": {},
            }
        ),
        "enrichment": json.dumps(
            {
                "institution_profile": {
                    "year_of_establishment": None,
                    "regulatory_body": "UGC",
                    "main_programs": ["Arts", "Science"],
                }
            }
        ),
    }

    repaired = repair_and_parse(ai_response)
    validated = validate_data(repaired)
    score_data = compute_final_score(validated)
    report = build_report(validated, score_data)

    assert validated["institution_profile"]["year_of_establishment"] == 1925
    assert report["institution_profile"]["year_of_establishment"] == 1925
