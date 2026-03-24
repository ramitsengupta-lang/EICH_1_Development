"""
GEMINI EXTRACTION TEST
Purpose:
Verify Gemini extraction independently from the EICH pipeline.
"""

import json
from google import genai


# ---------------------------------
# Load API Key
# ---------------------------------

with open("Gemini API Key.txt", "r", encoding="utf-8") as f:
    api_key = f.read().strip()

if not api_key:
    raise ValueError("Gemini API key not found")

client = genai.Client(api_key=api_key)


# ---------------------------------
# Test Institution
# ---------------------------------

institution = "Loyola College"
city = "Chennai"
country = "India"


# ---------------------------------
# Prompt
# ---------------------------------

prompt = f"""
You are an educational institution data extraction system.

Institution:
{institution}
City:
{city}
Country:
{country}

Collect verified institutional information.

Return ONLY valid JSON with the following structure:

{{
  "institution_name": "",
  "city": "",
  "country": "",
  "affiliating_university": "",
  "naac_grade": "",
  "placement_rate_percent": null,
  "median_salary_lpa": null,
  "highest_salary_lpa": null,
  "top_recruiters": []
}}

Rules:

1. Return JSON only.
2. Do not include explanations.
3. If data is unavailable return null.
4. Percentages must be numbers (example: 85 not "85%").
5. Use authoritative sources such as official websites, NAAC, UGC, NIRF.
"""


# ---------------------------------
# Gemini Call
# ---------------------------------

print("\nCalling Gemini...\n")

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    config={
        "temperature": 0.2,
        "max_output_tokens": 1500,
        "response_mime_type": "application/json"
    }
)


# ---------------------------------
# Raw Output
# ---------------------------------

print("----- RAW RESPONSE -----\n")
print(response.text)


# ---------------------------------
# JSON Parsing
# ---------------------------------

print("\n----- PARSED JSON -----\n")

try:
    data = json.loads(response.text)
    print(json.dumps(data, indent=2))

except Exception as e:
    print("JSON parsing failed.")
    print(e)