"""
Deterministic normalization for governing body semantics.
"""

import re


CONTROLLED_ENTITY_TYPES = {
    "Trust",
    "Society",
    "Religious Order",
    "University",
    "Deemed University",
    "Government",
    "Company",
    "Private Foundation",
    "NGO",
    "Cooperative",
    "Diocese",
    "Educational Group",
    "Autonomous Body",
    "Unknown",
}

ENTITY_TYPE_ALIASES = {
    "trust": "Trust",
    "charitable trust": "Trust",
    "educational trust": "Trust",
    "public trust": "Trust",
    "society": "Society",
    "registered society": "Society",
    "educational society": "Society",
    "religious order": "Religious Order",
    "religious congregation": "Religious Order",
    "congregation": "Religious Order",
    "jesuit order": "Religious Order",
    "university": "University",
    "state university": "University",
    "private university": "University",
    "deemed university": "Deemed University",
    "deemed to be university": "Deemed University",
    "government": "Government",
    "state government": "Government",
    "central government": "Government",
    "company": "Company",
    "private limited company": "Company",
    "section 8 company": "Company",
    "foundation": "Private Foundation",
    "private foundation": "Private Foundation",
    "ngo": "NGO",
    "non-governmental organization": "NGO",
    "cooperative": "Cooperative",
    "co-operative": "Cooperative",
    "diocese": "Diocese",
    "archdiocese": "Diocese",
    "educational group": "Educational Group",
    "group": "Educational Group",
    "autonomous body": "Autonomous Body",
    "autonomous institution": "Autonomous Body",
}

ENTITY_NAME_HINTS = [
    ("deemed to be university", "Deemed University"),
    ("deemed university", "Deemed University"),
    ("university", "University"),
    ("trust", "Trust"),
    ("society", "Society"),
    ("foundation", "Private Foundation"),
    ("jesuit", "Religious Order"),
    ("society of jesus", "Religious Order"),
    ("congregation", "Religious Order"),
    ("order", "Religious Order"),
    ("diocese", "Diocese"),
    ("archdiocese", "Diocese"),
    ("government", "Government"),
    ("ministry", "Government"),
    ("department of", "Government"),
    ("limited", "Company"),
    ("pvt ltd", "Company"),
    ("private limited", "Company"),
    ("section 8", "Company"),
    ("cooperative", "Cooperative"),
    ("co-operative", "Cooperative"),
    ("group", "Educational Group"),
]

GENERIC_COMMITTEE_LABELS = {
    "board of management",
    "board of governors",
    "board of trustees",
    "board of directors",
    "board of studies",
    "governing body",
    "governing council",
    "management committee",
    "executive council",
    "general council",
    "academic council",
    "syndicate",
    "senate",
}

COMMITTEE_TYPE_ALIASES = {
    "board of management": "Board",
    "board of governors": "Board",
    "board of trustees": "Board",
    "board of directors": "Board",
    "governing body": "Board",
    "governing council": "Council",
    "executive council": "Council",
    "general council": "Council",
    "academic council": "Council",
    "management committee": "Committee",
    "board": "Board",
    "council": "Council",
    "committee": "Committee",
    "senate": "Senate",
    "syndicate": "Syndicate",
}

LEGAL_ENTITY_FALLBACK_LABEL = "Legal governing entity not verified"


def _clean_string(value):
    if value in [None, "", "null"]:
        return None

    if not isinstance(value, str):
        value = str(value)

    value = re.sub(r"\s+", " ", value).strip()
    return value or None


def _normalize_key(value: str | None) -> str:
    cleaned = _clean_string(value)
    if not cleaned:
        return ""
    return re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()


def _is_generic_committee_label(value: str | None) -> bool:
    key = _normalize_key(value)
    if not key:
        return False
    if key in GENERIC_COMMITTEE_LABELS:
        return True
    return any(token in key for token in COMMITTEE_TYPE_ALIASES)


def _normalize_committee_type(value: str | None) -> str | None:
    key = _normalize_key(value)
    if not key:
        return None
    for alias, normalized in COMMITTEE_TYPE_ALIASES.items():
        if alias in key:
            return normalized
    return None


def normalize_entity_type(raw_type, raw_name=None) -> str:
    key = _normalize_key(raw_type)
    if key in ENTITY_TYPE_ALIASES:
        return ENTITY_TYPE_ALIASES[key]

    name_key = _normalize_key(raw_name)
    for hint, normalized in ENTITY_NAME_HINTS:
        if hint in name_key:
            return normalized

    return "Unknown"


def governing_body_has_confident_legal_entity(governing_body: dict) -> bool:
    name = _clean_string(governing_body.get("name"))
    entity_type = _clean_string(governing_body.get("type"))

    if not name or _is_generic_committee_label(name):
        return False

    return normalize_entity_type(entity_type, name) != "Unknown"


def normalize_governing_body(governing_body: dict | None) -> tuple[dict, list[str]]:
    governing_body = dict(governing_body or {})
    warnings = []

    raw_name = _clean_string(governing_body.get("name"))
    raw_type = _clean_string(governing_body.get("type"))

    entity_name = raw_name
    entity_type = normalize_entity_type(raw_type, raw_name)
    committee_name = _clean_string(governing_body.get("governing_committee_name"))
    committee_type = _clean_string(governing_body.get("governing_committee_type"))

    name_is_generic = _is_generic_committee_label(raw_name)
    type_is_generic = _is_generic_committee_label(raw_type)
    duplicate_generic = (
        raw_name
        and raw_type
        and _normalize_key(raw_name) == _normalize_key(raw_type)
        and name_is_generic
    )

    if duplicate_generic:
        warnings.append(
            "Governing body legal entity was duplicated with a generic committee label; "
            "moved committee data out of legal entity fields."
        )
        entity_name = None
        entity_type = "Unknown"
        committee_name = committee_name or raw_name
        committee_type = committee_type or _normalize_committee_type(raw_type) or "Board"

    elif name_is_generic:
        warnings.append(
            "Governing body name looked like a committee label rather than a legal controlling organization."
        )
        committee_name = committee_name or raw_name
        committee_type = committee_type or _normalize_committee_type(raw_name)
        entity_name = None
        if type_is_generic or entity_type == "Unknown":
            entity_type = "Unknown"

    elif type_is_generic:
        warnings.append(
            "Governing body type looked like a committee label; normalized legal entity type from the entity name."
        )
        committee_name = committee_name or raw_type
        committee_type = committee_type or _normalize_committee_type(raw_type)
        entity_type = normalize_entity_type(None, raw_name)

    if entity_type not in CONTROLLED_ENTITY_TYPES:
        warnings.append(
            f"Governing body type '{entity_type}' was outside the controlled taxonomy; normalized to Unknown."
        )
        entity_type = "Unknown"

    if entity_name and entity_type == "Unknown":
        warnings.append(
            "Governing body legal entity name is present but entity type could not be normalized."
        )

    if not entity_name and committee_name and not committee_type:
        committee_type = _normalize_committee_type(committee_name)

    if committee_name and not committee_type:
        committee_type = "Committee"

    normalized = dict(governing_body)
    normalized["raw_name"] = raw_name
    normalized["raw_type"] = raw_type
    normalized["name"] = entity_name
    normalized["type"] = entity_type
    normalized["governing_committee_name"] = committee_name
    normalized["governing_committee_type"] = committee_type
    normalized["legal_entity_confidence"] = (
        "high" if entity_name and entity_type != "Unknown" else "low"
    )
    normalized["fallback_entity_label"] = (
        None if normalized["legal_entity_confidence"] == "high"
        else LEGAL_ENTITY_FALLBACK_LABEL
    )

    return normalized, warnings
