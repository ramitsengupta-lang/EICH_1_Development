from src.reporting_engine.report_builder import build_report
from src.validation.validator import validate_data


def _base_payload(governing_body: dict) -> dict:
    return {
        "institution_profile": {
            "institution_name": "Example Institute",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "country": "India",
        },
        "governing_body": governing_body,
        "financial_profile": {},
        "outcome_strength": {},
    }


def _build_report_from_governing_body(governing_body: dict) -> tuple[dict, dict]:
    validated = validate_data(_base_payload(governing_body))
    report = build_report(validated, {})
    return validated, report


def test_deemed_university_separates_committee_from_legal_entity_slot():
    validated, report = _build_report_from_governing_body(
        {
            "name": "Board of Management",
            "type": "Deemed University",
        }
    )

    assert validated["governing_body"]["name"] is None
    assert validated["governing_body"]["type"] == "Deemed University"
    assert validated["governing_body"]["governing_committee_name"] == "Board of Management"
    assert validated["governing_body"]["governing_committee_type"] == "Board"
    assert any(
        "committee label" in warning
        for warning in validated["governing_body"]["quality_warnings"]
    )
    assert report["governing_body"]["entity_name"] == "Legal governing entity not verified"
    assert report["governing_body"]["entity_name_is_fallback"] is True


def test_society_case_normalizes_type_without_fallback():
    validated, report = _build_report_from_governing_body(
        {
            "name": "Loyola Academy Society",
            "type": "registered society",
        }
    )

    assert validated["governing_body"]["name"] == "Loyola Academy Society"
    assert validated["governing_body"]["type"] == "Society"
    assert report["governing_body"]["entity_name"] == "Loyola Academy Society"
    assert report["governing_body"]["entity_name_is_fallback"] is False


def test_religious_order_case_normalizes_aliases():
    validated, report = _build_report_from_governing_body(
        {
            "name": "Society of Jesus",
            "type": "Jesuit Order",
        }
    )

    assert validated["governing_body"]["type"] == "Religious Order"
    assert report["governing_body"]["entity_type"] == "Religious Order"
    assert report["governing_body"]["entity_name"] == "Society of Jesus"


def test_duplicate_generic_input_becomes_committee_with_warning():
    validated, report = _build_report_from_governing_body(
        {
            "name": "Board of Management",
            "type": "Board of Management",
        }
    )

    assert validated["governing_body"]["name"] is None
    assert validated["governing_body"]["type"] == "Unknown"
    assert validated["governing_body"]["governing_committee_name"] == "Board of Management"
    assert validated["governing_body"]["governing_committee_type"] == "Board"
    assert any(
        "duplicated with a generic committee label" in warning
        for warning in validated["quality_warnings"]
    )
    assert report["governing_body"]["entity_name"] == "Legal governing entity not verified"
    assert report["governing_body"]["governing_committee_name"] == "Board of Management"
