"""
EICH SYSTEM
STEP 4 — Institution Normalizer

Purpose
-------
Generate a canonical institution key used across the system.

This key will be used for:
- cache filenames
- identity normalization
- preventing duplicate institution records

Example
-------
Input:
Saint Joseph's College, Chennai

Output:
saint_josephs_college_chennai_tamil_nadu
"""

import re
from typing import Dict


def clean_text(text: str) -> str:
    """
    Convert text to lowercase and remove punctuation.
    """

    if not text:
        return ""

    text = text.lower()

    # remove punctuation
    text = re.sub(r"[^\w\s]", "", text)

    return text.strip()


def expand_abbreviations(text: str) -> str:
    """
    Expand common abbreviations.
    """

    abbreviation_map = {
        "st": "saint",
        "inst": "institute",
        "tech": "technology",
        "engg": "engineering"
    }

    words = text.split()

    expanded_words = [
        abbreviation_map.get(word, word) for word in words
    ]

    return " ".join(expanded_words)


def replace_spaces(text: str) -> str:
    """
    Replace spaces with underscores.
    """

    return re.sub(r"\s+", "_", text)


def normalize_institution_name(name: str) -> str:
    """
    Normalize institution name.
    """

    name = clean_text(name)

    name = expand_abbreviations(name)

    name = replace_spaces(name)

    return name


def generate_institution_key(identity: Dict, debug=False) -> str:
    """
    Generate canonical institution key.

    Uses:
    institution name
    city
    state
    """

    name = identity.get("official_name", "")
    city = identity.get("city", "")
    state = identity.get("state", "")

    normalized_name = normalize_institution_name(name)
    normalized_city = normalize_institution_name(city)
    normalized_state = normalize_institution_name(state)

    parts = [
        normalized_name,
        normalized_city,
        normalized_state
    ]

    # remove empty parts
    parts = [p for p in parts if p]

    return "_".join(parts)


if __name__ == "__main__":
    """
    Local test block
    """

    sample_identity = {
        "official_name": "St Joseph's College",
        "city": "Chennai",
        "state": "Tamil Nadu"
    }

    key = generate_institution_key(sample_identity)

    print("Canonical Institution Key:")
    print(key)