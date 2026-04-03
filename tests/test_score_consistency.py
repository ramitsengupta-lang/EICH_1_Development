from copy import deepcopy

from src.scoring_engine.eich_scoring_engine import compute_final_score


def _base_payload():
    return {
        "institution_profile": {
            "institution_name": "Consistency College",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "country": "India",
            "naac_grade": "A++",
            "sanctioned_intake_total": 1200,
        },
        "financial_profile": {
            "revenue": None,
            "margins": None,
        },
        "outcome_strength": {
            "placement_rate_overall": 76.0,
            "median_salary_overall": None,
            "top_recruiters": ["TCS", "Infosys", "Wipro"],
        },
    }


def test_repeatability_same_input_same_score():
    data = _base_payload()

    score_a = compute_final_score(deepcopy(data))
    score_b = compute_final_score(deepcopy(data))

    assert score_a["final_score"] == score_b["final_score"]
    assert score_a["outcome_strength_score"] == score_b["outcome_strength_score"]


def test_unknown_vs_low_observed_are_distinct_paths():
    missing_data = _base_payload()
    missing_data["outcome_strength"]["placement_rate_overall"] = None

    low_data = _base_payload()
    low_data["outcome_strength"]["placement_rate_overall"] = 0.0

    missing_score = compute_final_score(missing_data)
    low_score = compute_final_score(low_data)

    # Unknown placement falls back to recruiter proxy, observed 0.0 should not.
    assert missing_score["outcome_strength_score"] != low_score["outcome_strength_score"]
    assert missing_score["outcome_source"] == "inferred"


def test_out_of_range_values_are_normalized_deterministically():
    data = _base_payload()
    data["outcome_strength"]["placement_rate_overall"] = 200
    data["financial_profile"]["margins"] = -15

    result = compute_final_score(data)

    assert result["final_score"] >= 0
    assert result["final_score"] <= 100
    assert result.get("feature_snapshot_id")
