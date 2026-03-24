"""
EICH SYSTEM
STEP 8 â€” VALIDATOR (ENHANCED WITH TRUNCATION DETECTION)

Design:
âœ” Enforce critical data integrity (FAIL FAST)
âœ” Detect truncation/data loss
âœ” Normalize non-critical fields (SAFE CONTINUE)
âœ” No silent failures
âœ” RM / Credit-grade reliability
"""

from src.utils.associated_entity_matcher import (
    derive_confidence_tier,
    filter_associated_entities,
)
from src.utils.governing_body_normalizer import normalize_governing_body

# ----------------------------------------
# TRUNCATION DETECTION
# ----------------------------------------

def detect_suspicious_patterns(data: dict) -> list:
    """
    Detect patterns suggesting data loss/truncation.
    Returns list of warnings/issues found.
    """
    warnings = []

    # Check if outcome data is suspiciously empty despite good accreditation
    profile = data.get("institution_profile", {})
    outcome = data.get("outcome_strength", {})

    naac = profile.get("naac_grade")
    placement = outcome.get("placement_rate_overall")
    salary = outcome.get("median_salary_overall")
    recruiters = outcome.get("top_recruiters", [])

    # Flag: Top accreditation but zero outcomes (likely truncation)
    if (
        naac and
        naac.upper() in ["A++", "A", "A+"] and
        placement == 0 and
        salary == 0
    ):
        warnings.append(
            f"Data Quality: Top NAAC grade ({naac}) but zero placement/salary "
            f"(likely truncation in AI response)"
        )

    if placement not in [None, "", "null"] and salary in [None, "", "null"]:
        warnings.append(
            "Data Quality: Placement is available but median salary is missing; "
            "outcome strength may use inferred salary support."
        )

    # Check performance data completeness
    kmp = data.get("key_managerial_person", [])
    entities = data.get("associated_entities", [])
    relationships = data.get("relationship_map", [])

    # Flag: Autonomous/verified institution but no KMP (likely truncation)
    if (profile.get("naac_grade") or profile.get("affiliating_university")) and len(kmp) == 0:
        warnings.append(
            "Data Quality: Institution appears active but no KMP data extracted "
            "(likely truncation in AI response)"
        )

    # Flag: No relationships extracted (usually incomplete)
    if naac and len(relationships) == 0:
        warnings.append(
            "Data Quality: No relationships extracted "
            "(likely truncation in AI response)"
        )

    # Flag: Empty top_recruiters list when institution has data
    if placement not in [None, "", "null"] and placement > 0 and len(recruiters) == 0:
        warnings.append(
            f"Data Quality: Placement rate {placement}% but no top recruiters listed "
            f"(likely truncation in AI response)"
        )

    return warnings


def has_data_loss(data: dict) -> bool:
    """Check if data appears lost due to truncation."""
    warnings = detect_suspicious_patterns(data)
    return len(warnings) > 0


# ----------------------------------------
# UTILITY FUNCTIONS
# ----------------------------------------

def clean_numeric(value, default=None):
    """Ensure numeric fields are usable."""
    if value in [None, "", "null"]:
        return default
    try:
        return float(value)
    except:
        return default


def ensure_dict(data, key):
    """Ensure key exists as dict."""
    if key not in data or not isinstance(data[key], dict):
        data[key] = {}
    return data[key]


def ensure_list(data, key):
    """Ensure key exists as list."""
    if key not in data or not isinstance(data[key], list):
        data[key] = []
    return data[key]


# ----------------------------------------
# STRUCTURE VALIDATION
# ----------------------------------------

def validate_structure(data: dict):

    required_sections = [
        "institution_profile",
        "governing_body",
        "financial_profile",
        "outcome_strength"
    ]

    for section in required_sections:
        ensure_dict(data, section)

    return data


# ----------------------------------------
# INSTITUTION PROFILE
# ----------------------------------------

def validate_institution_profile(data: dict):

    profile = ensure_dict(data, "institution_profile")

    if (
        profile.get("year_of_establishment") in [None, "", "null"]
        and profile.get("year_established") not in [None, "", "null"]
    ):
        profile["year_of_establishment"] = profile.get("year_established")

    profile.setdefault("institution_name", None)
    profile.setdefault("city", None)
    profile.setdefault("state", None)
    profile.setdefault("country", "India")
    profile.setdefault("website", None)
    profile.setdefault("year_of_establishment", None)
    profile.setdefault("naac_grade", None)
    profile.setdefault("affiliating_university", None)
    profile.setdefault("sanctioned_intake_total", None)

    profile["year_of_establishment"] = clean_numeric(
        profile.get("year_of_establishment"),
        default=None
    )

    profile["sanctioned_intake_total"] = clean_numeric(
        profile.get("sanctioned_intake_total"),
        default=None
    )

    profile.pop("year_established", None)

    return profile


# ----------------------------------------
# FINANCIAL PROFILE
# ----------------------------------------

def validate_financial_profile(data: dict):

    financial = ensure_dict(data, "financial_profile")

    financial.setdefault("revenue", None)
    financial.setdefault("margins", None)

    financial["revenue"] = clean_numeric(financial.get("revenue"))
    financial["margins"] = clean_numeric(financial.get("margins"))

    return financial


# ----------------------------------------
# GOVERNING BODY
# ----------------------------------------

def validate_governing_body(data: dict):

    governing_body = ensure_dict(data, "governing_body")

    governing_body.setdefault("name", None)
    governing_body.setdefault("type", None)
    governing_body.setdefault("location", None)
    governing_body.setdefault("year_established", None)
    governing_body.setdefault("registered_address", None)
    governing_body.setdefault("institutions_operated", [])
    governing_body.setdefault("governing_committee_name", None)
    governing_body.setdefault("governing_committee_type", None)

    ensure_list(governing_body, "institutions_operated")

    normalized_governing_body, warnings = normalize_governing_body(governing_body)
    normalized_governing_body["quality_warnings"] = warnings
    data["governing_body"] = normalized_governing_body

    return normalized_governing_body


# ----------------------------------------
# OUTCOME STRENGTH
# ----------------------------------------

def validate_outcome_strength(data: dict):

    outcome = ensure_dict(data, "outcome_strength")

    outcome.setdefault("placement_rate_overall", None)
    outcome.setdefault("median_salary_overall", None)
    outcome.setdefault("top_recruiters", [])

    outcome["placement_rate_overall"] = clean_numeric(
        outcome.get("placement_rate_overall"),
        default=None
    )

    outcome["median_salary_overall"] = clean_numeric(
        outcome.get("median_salary_overall"),
        default=None
    )

    ensure_list(outcome, "top_recruiters")

    return outcome


# ----------------------------------------
# OPTIONAL SECTIONS
# ----------------------------------------

def validate_optional_sections(data: dict):

    ensure_list(data, "key_managerial_person")
    ensure_list(data, "associated_entities")
    ensure_list(data, "relationship_map")
    ensure_list(data, "institution_network")
    # AI banking indicators are optional/debug-only; report output is computed deterministically.
    ensure_list(data, "banking_opportunity_indicators")

    return data


def validate_associated_entities(data: dict):
    validated_entities = []

    for entity in filter_associated_entities(data):
        if not isinstance(entity, dict):
            continue

        name = entity.get("name")
        entity_type = entity.get("type")
        relationship = entity.get("relationship")

        if not all(
            isinstance(value, str) and value.strip()
            for value in [name, entity_type, relationship]
        ):
            continue

        cleaned = {
            "name": name.strip(),
            "type": entity_type.strip(),
            "relationship": relationship.strip(),
        }

        confidence = entity.get("confidence")
        if isinstance(confidence, (int, float)):
            cleaned["confidence"] = max(0.0, min(1.0, float(confidence)))
        else:
            cleaned["confidence"] = 0.5

        cleaned["confidence_tier"] = derive_confidence_tier(cleaned["confidence"])

        evidence = entity.get("evidence")
        if isinstance(evidence, dict):
            cleaned["evidence"] = {
                "governing_body_match": evidence.get("governing_body_match"),
                "kmp_matches": evidence.get("kmp_matches", []),
                "source": evidence.get("source"),
            }

        verification_needed = entity.get("verification_needed")
        if isinstance(verification_needed, bool):
            cleaned["verification_needed"] = verification_needed

        validated_entities.append(cleaned)

    data["associated_entities"] = validated_entities
    return validated_entities


# ----------------------------------------
# CRITICAL FIELD VALIDATION (FAIL FAST)
# ----------------------------------------

def validate_critical_fields(data: dict):

    profile = data.get("institution_profile", {})

    if not profile.get("institution_name"):
        raise ValueError("Critical field missing: institution_name")

    if not profile.get("city"):
        raise ValueError("Critical field missing: city")

    if not profile.get("state"):
        raise ValueError("Critical field missing: state")

    return True


# ----------------------------------------
# MAIN VALIDATION FUNCTION
# ----------------------------------------

def validate_data(data: dict, debug=False):

    # Step 1: Structure
    validate_structure(data)

    # Step 2: Normalize
    validate_institution_profile(data)
    validate_governing_body(data)
    validate_financial_profile(data)
    validate_outcome_strength(data)
    validate_optional_sections(data)
    validate_associated_entities(data)

    # Step 3: Critical validation (FAIL FAST)
    validate_critical_fields(data)

    # Step 4: Data quality checks (truncation detection)
    quality_warnings = detect_suspicious_patterns(data)
    quality_warnings.extend(data.get("governing_body", {}).get("quality_warnings", []))
    data["quality_warnings"] = list(dict.fromkeys(quality_warnings))

    if data["quality_warnings"]:
        print("\n[DATA QUALITY WARNINGS]")
        for warning in data["quality_warnings"]:
            print(warning)
        print("\nNote: Scoring may be affected by data loss. "
              "Recommend re-extraction with improved prompts.\n")

    if debug:
        print("\n[VALIDATOR OUTPUT]\n")
        print(data)

    return data
