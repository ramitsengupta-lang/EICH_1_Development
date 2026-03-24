"""
EICH SYSTEM
STEP 3 — AI IDENTIFIER

Purpose
-------
Identify the correct institution entity and create a clean identity
anchor for downstream extraction.

This module:
1. Calls Gemini
2. Resolves ambiguity
3. Returns structured identity JSON

Output is used by:
→ entity_disambiguator
→ ai_extractor
"""

import json
import os
from google import genai
from google.genai import types

from src.ai_engine.json_repair import repair_and_parse


API_KEY_FILE = "Gemini API Key.txt"


# ----------------------------------------
# LOAD API KEY
# ----------------------------------------

def load_api_key():
    if not os.path.exists(API_KEY_FILE):
        raise FileNotFoundError("Gemini API Key.txt not found.")

    with open(API_KEY_FILE, "r", encoding="utf-8") as f:
        key = f.read().strip()

    if not key:
        raise ValueError("Gemini API key is empty.")

    return key


# ----------------------------------------
# GEMINI CALL
# ----------------------------------------

def call_gemini(prompt: str) -> str:
    api_key = load_api_key()

    # google.genai uses Client() instead of configure()+GenerativeModel()
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            max_output_tokens=1500,
        ),
    )

    text = response.text if response else ""

    print("\n==============================")
    print("[IDENTIFIER RAW OUTPUT]")
    print("==============================\n")
    print(text if text else "EMPTY RESPONSE")
    print("\n==============================\n")

    if not text or text.strip() == "":
        raise ValueError("Gemini returned empty response")

    return text


# ----------------------------------------
# PROMPT BUILDER
# ----------------------------------------

def build_identifier_prompt(institution_name: str, city: str) -> str:

    return f"""Identify the institution: {institution_name}, {city}, India

Return ONLY this JSON (no text before/after):
{{
  "official_name": "",
  "website": null,
  "city": "",
  "state": "",
  "country": "India",
  "affiliating_university": null,
  "year_of_establishment": null,
  "confidence_score": "high|medium|low",
  "verification_status": "verified|unverified",
  "verification_sources": [],
  "disambiguation_candidates": []
}}

Rules:
- Find the primary institution matching this name+city
- Website: null if unsure
- year_of_establishment: null if unknown
- confidence_score: "low" if multiple matches exist
- disambiguation_candidates: empty if single match, else list alternatives
"""


# ----------------------------------------
# MAIN FUNCTION
# ----------------------------------------

def identify_institution(institution_name: str, city: str, debug=False) -> dict:

    print("[AI] Identifying institution...")

    prompt = build_identifier_prompt(institution_name, city)

    response_text = call_gemini(prompt)

    try:
        identity = repair_and_parse(response_text, debug=debug)

        if not isinstance(identity, dict) or not identity:
            raise ValueError("No recoverable JSON object found in Gemini response")

        if not identity.get("official_name"):
            raise ValueError("Recovered JSON is missing required field: official_name")

        identity.setdefault("year_of_establishment", None)

        candidates = identity.get("disambiguation_candidates")
        if not isinstance(candidates, list):
            identity["disambiguation_candidates"] = []
        else:
            normalized_candidates = []
            for candidate in candidates:
                if not isinstance(candidate, dict):
                    continue
                candidate.setdefault("official_name", None)
                candidate.setdefault("city", None)
                candidate.setdefault("state", None)
                candidate.setdefault("website", None)
                candidate.setdefault("affiliating_university", None)
                candidate.setdefault("year_of_establishment", None)
                candidate.setdefault("verification_sources", [])
                normalized_candidates.append(candidate)
            identity["disambiguation_candidates"] = normalized_candidates

        if debug:
            print("\n[EXTRACTED JSON OBJECT]\n")
            print(json.dumps(identity, indent=2, ensure_ascii=False))

    except Exception as e:
        print("\n[IDENTIFIER PARSE ERROR]")
        print("Raw response:", response_text)
        raise ValueError(f"Identifier JSON parsing failed: {str(e)}")

    return identity


# ----------------------------------------
# TEST
# ----------------------------------------

if __name__ == "__main__":

    result = identify_institution("Loyola College", "Chennai")

    print("\n--- IDENTIFIED ENTITY ---\n")
    print(json.dumps(result, indent=2))
