"""
EICH SYSTEM
STEP 10 â€” REPORT BUILDER (FINAL STABLE VERSION)

Purpose:
Transform validated_data + score_data into RM-ready report JSON.

Design:
âœ” Uses validated_data as single source of truth
âœ” No dependency on raw extractor output
âœ” Safe null handling
âœ” Schema-aligned
"""

import json
from datetime import datetime

from src.config.trustee_hierarchy import (
    DEFAULT_TRUSTEES,
    TRUSTEE_HIERARCHY,
    TRUSTEE_TYPE_ALIASES,
)
from src.utils.governing_body_normalizer import (
    LEGAL_ENTITY_FALLBACK_LABEL,
    governing_body_has_confident_legal_entity,
)


# ----------------------------------------
# SAFE VALUE HANDLER
# ----------------------------------------

def clean(value, default=None):
    if value in [None, "", "null"]:
        return default
    return value


def is_populated(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        normalized = value.strip().lower()
        return normalized not in {"", "no data", "null", "unknown", "na"}
    if isinstance(value, (list, tuple, set)):
        return len(value) > 0
    if isinstance(value, dict):
        return len(value) > 0
    return True


def compute_section_accuracy(section_name: str, checks: list[dict], penalty_points: int = 0) -> dict:
    total_weight = sum(check["weight"] for check in checks) or 1
    covered_weight = sum(
        check["weight"]
        for check in checks
        if is_populated(check.get("value"))
    )

    raw_percent = (covered_weight / total_weight) * 100
    final_percent = max(0.0, round(raw_percent - penalty_points, 2))

    return {
        "section_name": section_name,
        "accuracy_percent": final_percent,
        "covered_weight": covered_weight,
        "total_weight": total_weight,
        "penalty_points": penalty_points,
        "checks": [
            {
                "field": check["field"],
                "weight": check["weight"],
                "present": is_populated(check.get("value")),
            }
            for check in checks
        ],
    }


# ----------------------------------------
# HEADER
# ----------------------------------------

def build_header(data: dict):

    profile = data.get("institution_profile", {})

    return {
        "institution_name": clean(profile.get("institution_name")),
        "city": clean(profile.get("city")),
        "state": clean(profile.get("state")),
        "country": clean(profile.get("country")),
        "report_date": datetime.now().strftime("%d-%b-%Y %H:%M")
    }


# ----------------------------------------
# SCORE SUMMARY
# ----------------------------------------

def build_score_summary(score_data: dict):

    return {
        "eich_score": score_data.get("final_score", 0),

        "financial_strength_score": score_data.get("financial_strength_score", 0),

        "outcome_strength_score": score_data.get("outcome_strength_score", 0),

        "gatekeeper_status": score_data.get("rating", "NA"),
        "outcome_score_source": score_data.get("outcome_source", "reported"),

        "score_multipliers": {
            "accreditation_multiplier": score_data.get("accreditation_multiplier", 1),
            "institution_vintage_multiplier": score_data.get("vintage_multiplier", 1),
            "city_tier_multiplier": score_data.get("city_multiplier", 1)
        },

        "score_explanation": score_data.get("score_explanation", [])
    }

# ----------------------------------------
# SCORE EXPLANATION
# ----------------------------------------

def build_score_explanation(score_data: dict):

    return {
        "financial_strength_score": clean(score_data.get("financial_strength_score"), 0),
        "outcome_strength_score": clean(score_data.get("outcome_strength_score"), 0),
        "financial_model_used": clean(score_data.get("financial_model_used"), "unknown"),
        "remarks": clean(score_data.get("remarks"), "")
    }


# ----------------------------------------
# INSTITUTION PROFILE
# ----------------------------------------

def build_institution_profile(data: dict):

    profile = data.get("institution_profile", {})
    main_programs = profile.get("main_programs", [])

    if not main_programs:
        main_programs = ["No data"]

    return {
        "institution_name": clean(profile.get("institution_name")),
        "website": clean(profile.get("website")),
        "year_of_establishment": clean(
            profile.get("year_of_establishment"),
            "No data",
        ),
        "regulatory_body": clean(profile.get("regulatory_body"), "No data"),
        "naac_grade": clean(profile.get("naac_grade")),
        "affiliating_university": clean(profile.get("affiliating_university")),
        "sanctioned_intake_total": clean(profile.get("sanctioned_intake_total")),
        "main_programs": main_programs,
    }

# ----------------------------------------
# GOVERNING BODY
# ----------------------------------------

def build_governing_body(data: dict):

    gb = data.get("governing_body", {})
    has_confident_legal_entity = governing_body_has_confident_legal_entity(gb)
    entity_name = clean(gb.get("name"))
    entity_type = clean(gb.get("type"))

    return {
        "entity_name": entity_name if has_confident_legal_entity else LEGAL_ENTITY_FALLBACK_LABEL,
        "entity_type": entity_type,
        "governing_committee_name": clean(gb.get("governing_committee_name")),
        "governing_committee_type": clean(gb.get("governing_committee_type")),
        "year_established": clean(gb.get("year_established"), "No data"),
        "registered_address": clean(gb.get("registered_address"), "No data"),
        "institutions_operated": gb.get("institutions_operated", []) or ["No data"],
        "key_trustees": extract_trustees(gb),
        "entity_name_is_fallback": not has_confident_legal_entity,
        "quality_warnings": gb.get("quality_warnings", []),
    }


def extract_trustees(governing_body: dict) -> list[dict]:
    governing_body_type = clean(governing_body.get("type"), "")
    normalized_type = str(governing_body_type).strip()

    if not normalized_type:
        return DEFAULT_TRUSTEES.copy()

    canonical_type = TRUSTEE_TYPE_ALIASES.get(
        normalized_type.lower(),
        normalized_type,
    )
    trustees = TRUSTEE_HIERARCHY.get(canonical_type)

    if trustees:
        return [trustee.copy() for trustee in trustees]

    return DEFAULT_TRUSTEES.copy()
# ----------------------------------------
# FINANCIAL PROFILE
# ----------------------------------------

def build_financial_profile(data: dict, score_data: dict):

    financial = data.get("financial_profile", {})

    return {
        "revenue": clean(financial.get("revenue")),
        "margins": clean(financial.get("margins")),
        "financial_model_used": clean(score_data.get("financial_model_used"), "proxy")
    }


# ----------------------------------------
# OUTCOME STRENGTH
# ----------------------------------------

def build_outcome_strength(data: dict, score_data: dict):

    outcome = data.get("outcome_strength", {})
    placement = outcome.get("placement_rate_overall")

    salary = outcome.get("median_salary_overall")
    salary_inferred = False

    try:
        salary_value = float(salary)
    except (TypeError, ValueError):
        if placement not in [None, "", "null"]:
            salary_lpa = 4.0
            salary_inferred = True
        else:
            salary_lpa = None
    else:
        salary_lpa = round(salary_value / 100000, 2)

    return {
        "placement_rate_percent": placement,
        "median_salary_lpa": salary_lpa,
        "higher_studies_percent": outcome.get("higher_studies_percent"),
        "top_recruiters": outcome.get("top_recruiters", []),
        "median_salary_inferred": salary_inferred,
        "inference_note": (
            "Median salary shown as a conservative inferred fallback because "
            "reported salary data was missing."
            if salary_inferred else None
        ),
        "outcome_source": score_data.get("outcome_source", "reported"),
    }


# ----------------------------------------
# BANKING OPPORTUNITY INDICATORS
# ----------------------------------------

def build_banking_opportunity_indicators(validated_data: dict) -> list[dict]:
    indicators = []

    financial_profile = validated_data.get("financial_profile", {})
    outcome_strength = validated_data.get("outcome_strength", {})
    institution_profile = validated_data.get("institution_profile", {})
    governing_body = validated_data.get("governing_body", {})

    revenue = financial_profile.get("revenue")
    placement_rate = outcome_strength.get("placement_rate_overall")
    median_salary = outcome_strength.get("median_salary_overall")
    top_recruiters = outcome_strength.get("top_recruiters", [])
    sanctioned_intake = institution_profile.get("sanctioned_intake_total")
    main_programs = institution_profile.get("main_programs", [])
    governing_type = governing_body.get("type")
    institutions_operated = governing_body.get("institutions_operated", [])

    try:
        revenue_value = float(revenue)
    except (TypeError, ValueError):
        revenue_value = None

    try:
        placement_rate_value = float(placement_rate)
    except (TypeError, ValueError):
        placement_rate_value = None

    try:
        median_salary_value = float(median_salary)
    except (TypeError, ValueError):
        median_salary_value = None

    try:
        sanctioned_intake_value = float(sanctioned_intake)
    except (TypeError, ValueError):
        sanctioned_intake_value = None

    main_programs = main_programs or []
    top_recruiters = top_recruiters or []
    institutions_operated = institutions_operated or []

    # Fee collection opportunity from scale or revenue.
    if (
        (revenue_value is not None and revenue_value > 10) or
        (sanctioned_intake_value is not None and sanctioned_intake_value > 1000)
    ):
        indicators.append({
            "indicator_type": "Fee Collection",
            "description": (
                f"Tuition fee collection for {len(main_programs)} programs "
                f"with intake of {sanctioned_intake_value if sanctioned_intake_value is not None else 'unknown'} students"
            ),
            "potential_value": (
                "High"
                if sanctioned_intake_value is not None and sanctioned_intake_value > 1000
                else "Medium"
            ),
        })

    # Salary disbursement opportunity from placement and salary outcomes.
    if placement_rate_value is not None and placement_rate_value > 0.5 and median_salary_value is not None:
        indicators.append({
            "indicator_type": "Salary Disbursement",
            "description": (
                f"Salary payments for {placement_rate_value}% placed students "
                f"at median {median_salary_value} LPA"
            ),
            "potential_value": "High" if placement_rate_value > 70 else "Medium",
        })

    # Student loan opportunity for large/professional-program institutions.
    professional_keywords = ["MBA", "MCA", "Engineering", "Medical"]
    has_professional_program = any(
        any(keyword in str(program) for keyword in professional_keywords)
        for program in main_programs
    )

    if (
        (sanctioned_intake_value is not None and sanctioned_intake_value > 500) or
        has_professional_program
    ):
        indicators.append({
            "indicator_type": "Student Loans",
            "description": (
                f"Education loans for {sanctioned_intake_value if sanctioned_intake_value is not None else 'unknown'} "
                f"students in professional programs"
            ),
            "potential_value": (
                "High"
                if sanctioned_intake_value is not None and sanctioned_intake_value > 1000
                else "Medium"
            ),
        })

    # Infrastructure financing opportunity for multi-institution operators.
    if governing_type in ["Trust", "Society"] and len(institutions_operated) > 1:
        indicators.append({
            "indicator_type": "Infrastructure Financing",
            "description": (
                f"Campus expansion loans for {len(institutions_operated)} operated institutions"
            ),
            "potential_value": "Medium",
        })

    # Corporate banking opportunity from strong recruiter network.
    if len(top_recruiters) > 3:
        indicators.append({
            "indicator_type": "Corporate Banking",
            "description": (
                f"Salary accounts and partnerships with recruiters like "
                f"{', '.join(top_recruiters[:3])}"
            ),
            "potential_value": "Medium",
        })

    # Fallback for institutions with moderate student scale.
    if (
        not indicators and
        sanctioned_intake_value is not None and
        sanctioned_intake_value > 200
    ):
        indicators.append({
            "indicator_type": "General Banking Services",
            "description": (
                f"General banking for institution with {sanctioned_intake_value} student intake"
            ),
            "potential_value": "Low",
        })

    return indicators[:4]


def build_report_accuracy(report: dict) -> dict:
    governing_body = report.get("governing_body", {})
    institution_profile = report.get("institution_profile", {})
    outcome_strength = report.get("outcome_strength", {})

    eich_score_summary = report.get("eich_score_summary", {})
    financial_profile = report.get("financial_profile", {})
    outcome_source = eich_score_summary.get("outcome_score_source", "reported")
    financial_model = financial_profile.get("financial_model_used", "proxy")

    eich_score_penalty = 0
    if financial_model == "proxy":
        eich_score_penalty += 15
    if outcome_source == "recruiter_proxy":
        eich_score_penalty += 20
    elif outcome_source == "fallback":
        eich_score_penalty += 30

    section_definitions = [
        {
            "section": "Governing Body",
            "weight": 1.1,
            "penalty": 10 if governing_body.get("entity_name_is_fallback") else 0,
            "checks": [
                {"field": "entity_name", "weight": 3, "value": governing_body.get("entity_name")},
                {"field": "entity_type", "weight": 2, "value": governing_body.get("entity_type")},
                {"field": "year_established", "weight": 1, "value": governing_body.get("year_established")},
                {"field": "registered_address", "weight": 1, "value": governing_body.get("registered_address")},
                {"field": "institutions_operated", "weight": 2, "value": governing_body.get("institutions_operated")},
                {"field": "key_trustees", "weight": 2, "value": governing_body.get("key_trustees")},
            ],
        },
        {
            "section": "Institution Profile",
            "weight": 1.0,
            "penalty": 0,
            "checks": [
                {"field": "institution_name", "weight": 2, "value": institution_profile.get("institution_name")},
                {"field": "website", "weight": 1, "value": institution_profile.get("website")},
                {"field": "year_of_establishment", "weight": 1, "value": institution_profile.get("year_of_establishment")},
                {"field": "regulatory_body", "weight": 1, "value": institution_profile.get("regulatory_body")},
                {"field": "naac_grade", "weight": 1, "value": institution_profile.get("naac_grade")},
                {"field": "affiliating_university", "weight": 1, "value": institution_profile.get("affiliating_university")},
                {"field": "sanctioned_intake_total", "weight": 2, "value": institution_profile.get("sanctioned_intake_total")},
                {"field": "main_programs", "weight": 2, "value": institution_profile.get("main_programs")},
            ],
        },
        {
            "section": "EICH Score Summary",
            "weight": 1.0,
            "penalty": eich_score_penalty,
            "checks": [
                {"field": "eich_score", "weight": 3, "value": report.get("eich_score_summary", {}).get("eich_score")},
                {"field": "financial_strength_score", "weight": 2, "value": report.get("eich_score_summary", {}).get("financial_strength_score")},
                {"field": "outcome_strength_score", "weight": 2, "value": report.get("eich_score_summary", {}).get("outcome_strength_score")},
                {"field": "gatekeeper_status", "weight": 1, "value": report.get("eich_score_summary", {}).get("gatekeeper_status")},
                {"field": "score_multipliers", "weight": 1, "value": report.get("eich_score_summary", {}).get("score_multipliers")},
                {"field": "score_explanation", "weight": 1, "value": report.get("eich_score_summary", {}).get("score_explanation")},
            ],
        },
        {
            "section": "Outcome Strength",
            "weight": 1.2,
            "penalty": 8 if outcome_strength.get("median_salary_inferred") else 0,
            "checks": [
                {"field": "placement_rate_percent", "weight": 3, "value": outcome_strength.get("placement_rate_percent")},
                {"field": "median_salary_lpa", "weight": 3, "value": outcome_strength.get("median_salary_lpa")},
                {"field": "higher_studies_percent", "weight": 2, "value": outcome_strength.get("higher_studies_percent")},
                {"field": "top_recruiters", "weight": 2, "value": outcome_strength.get("top_recruiters")},
            ],
        },
        {
            "section": "Leadership & Network",
            "weight": 0.9,
            "penalty": 0,
            "checks": [
                {"field": "key_managerial_persons", "weight": 3, "value": report.get("key_managerial_persons")},
                {"field": "associated_entities", "weight": 2, "value": report.get("associated_entities")},
                {"field": "relationship_map", "weight": 2, "value": report.get("relationship_map")},
                {"field": "institution_network", "weight": 2, "value": report.get("institution_network")},
            ],
        },
        {
            "section": "Banking Opportunity",
            "weight": 0.8,
            "penalty": 0,
            "checks": [
                {"field": "banking_opportunity_indicators", "weight": 4, "value": report.get("banking_opportunity_indicators")},
                {"field": "quality_warnings", "weight": 1, "value": report.get("quality_warnings")},
            ],
        },
    ]

    section_accuracy = [
        compute_section_accuracy(
            section_name=section["section"],
            checks=section["checks"],
            penalty_points=section["penalty"],
        )
        for section in section_definitions
    ]

    section_accuracy_map = {s["section_name"]: s["accuracy_percent"] for s in section_accuracy}
    outcome_acc = section_accuracy_map.get("Outcome Strength", 100.0)
    profile_acc = section_accuracy_map.get("Institution Profile", 100.0)
    input_ceiling = round((outcome_acc * 1.2 + profile_acc * 1.0) / 2.2, 2)

    for s in section_accuracy:
        if s["section_name"] == "EICH Score Summary":
            s["accuracy_percent"] = min(s["accuracy_percent"], input_ceiling)
            break

    weighted_sum = 0.0
    total_weights = 0.0
    for section, section_score in zip(section_definitions, section_accuracy):
        section_weight = section["weight"]
        weighted_sum += section_score["accuracy_percent"] * section_weight
        total_weights += section_weight

    overall_accuracy = round(weighted_sum / total_weights, 2) if total_weights else 0.0

    return {
        "overall_accuracy_percent": overall_accuracy,
        "section_accuracy": section_accuracy,
        "weights_used": {
            section["section"]: section["weight"]
            for section in section_definitions
        },
        "logic_summary": [
            "Each section starts with weighted field completeness (present fields / expected fields).",
            "Fallback and inferred values reduce section accuracy to reflect confidence impact.",
            "Overall accuracy is a weighted mean of all section accuracies.",
            "This is a report-confidence signal for debugging, not a ground-truth benchmark score.",
        ],
    }
# ----------------------------------------
# MAIN BUILDER
# ----------------------------------------

def build_report(validated_data: dict, score_data: dict, debug=False):

    report = {
        "header": build_header(validated_data),

        "governing_body": build_governing_body(validated_data),

        "eich_score_summary": build_score_summary(score_data),

        "score_explanation": build_score_explanation(score_data),

        "key_managerial_persons": validated_data.get("key_managerial_person", []),

        "associated_entities": validated_data.get("associated_entities", []),

        "relationship_map": validated_data.get("relationship_map", []),

        "institution_profile": build_institution_profile(validated_data),

        "financial_profile": build_financial_profile(validated_data, score_data),

        "outcome_strength": build_outcome_strength(validated_data, score_data),

        "banking_opportunity_indicators": build_banking_opportunity_indicators(
            validated_data
        ),

        "institution_network": validated_data.get("institution_network", []),
        "quality_warnings": validated_data.get("quality_warnings", [])
    }

    report["report_accuracy"] = build_report_accuracy(report)

    if debug:
        print("\n[REPORT BUILDER OUTPUT]\n")
        print(json.dumps(report, indent=2))

    return report


# ----------------------------------------
# FILE WRITER
# ----------------------------------------

def save_report(report_json: dict, output_path: str):

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report_json, f, indent=2, ensure_ascii=False)

    return output_path
