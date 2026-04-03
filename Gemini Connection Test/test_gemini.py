from google import genai
from pathlib import Path

# locate project root
root_path = Path(__file__).resolve().parents[1]

# read API key
api_key_file = root_path / "Gemini API Key.txt"

with open(api_key_file, "r") as f:
    api_key = f.read().strip()

client = genai.Client(api_key=api_key)

prompt = """
Return JSON only.

{
  "institution_name": "example",
  "city": "example",
  "student_count": number
}

Use realistic values.
"""

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    config={
        "response_mime_type": "application/json",
        "temperature": 0.2,
        "max_output_tokens": 2048
    }
)

print("\nGemini Response:")
print(response.text)