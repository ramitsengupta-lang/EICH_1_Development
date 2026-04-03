"""
Configuration for deterministic trustee extraction by governing body type.
"""

TRUSTEE_HIERARCHY = {
    "Religious Order": [
        {"name": "Provincial Superior", "role": "Governing Authority"},
        {"name": "Vice Superior (Education)", "role": "Educational Oversight"},
    ],
    "Trust": [
        {"name": "Trust Chairman/President", "role": "Trustee"},
        {"name": "Trust Board Member", "role": "Board Governance"},
    ],
    "Society": [
        {"name": "Society President", "role": "Trustee"},
        {"name": "Society Secretary", "role": "Board Governance"},
    ],
    "Government": [
        {"name": "Government Secretary (Education)", "role": "Government Oversight"},
        {"name": "Director, Higher Education", "role": "Regulatory Authority"},
    ],
    "Private Foundation": [
        {"name": "Foundation Board President", "role": "Trustee"},
        {"name": "Foundation Board Member", "role": "Governance"},
    ],
    "Cooperative": [
        {"name": "Cooperative Board President", "role": "Trustee"},
        {"name": "General Secretary", "role": "Cooperative Governance"},
    ],
    "University": [
        {"name": "Chancellor", "role": "Institutional Oversight"},
        {"name": "Vice Chancellor", "role": "Academic Governance"},
    ],
    "Company": [
        {"name": "Board Chair", "role": "Trustee"},
        {"name": "Independent Director", "role": "Governance"},
    ],
    "NGO": [
        {"name": "Board President", "role": "Trustee"},
        {"name": "Executive Director", "role": "Governance"},
    ],
}

TRUSTEE_TYPE_ALIASES = {
    "religious order": "Religious Order",
    "trust": "Trust",
    "charitable trust": "Trust",
    "educational trust": "Trust",
    "society": "Society",
    "registered society": "Society",
    "government": "Government",
    "state government": "Government",
    "central government": "Government",
    "private foundation": "Private Foundation",
    "foundation": "Private Foundation",
    "cooperative": "Cooperative",
    "co-operative": "Cooperative",
    "university": "University",
    "company": "Company",
    "ngo": "NGO",
    "non-governmental organization": "NGO",
}

DEFAULT_TRUSTEES = [
    {"name": "Institutional Board", "role": "Governance"},
]
