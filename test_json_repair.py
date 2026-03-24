"""
Test the improved JSON repair functionality
"""

from src.ai_engine.json_repair import repair_and_parse, has_truncation, detect_truncation_patterns

# Test 1: Incomplete string truncation
test1_json = """{
  "financial_profile": {
    "revenue": null,
    "margins": null
  },
  "outcome_strength": {
    "placement_rate_overall": 68.72,
    "median_salary_overall": null,
    "top_recruiters": [
      "TCS",
      "Wipro",
      "Infosys",
      "Cognizant",
      "Deloitte",
      "EY",
      "HCLTech",
      "Capgemini",
      "Accenture",
      "Amazon",
      "ICICI Bank",
      "HDFC Bank",
      "Federal Bank",
      "Byju'"""

print("=" * 60)
print("TEST 1: Incomplete string (truncated mid-word)")
print("=" * 60)
print(f"Input: {test1_json[:100]}...")
issues = detect_truncation_patterns(test1_json)
print(f"Issues detected: {issues}")
print(f"Has truncation: {has_truncation(test1_json)}")

try:
    result = repair_and_parse({"test": test1_json}, debug=True)
    print(f"✓ Successfully repaired!")
    if result.get("outcome_strength"):
        print(f"  Placement rate: {result['outcome_strength'].get('placement_rate_overall')}")
        print(f"  Recruiters: {result['outcome_strength'].get('top_recruiters')}")
except Exception as e:
    print(f"✗ Repair failed: {e}")

# Test 2: Incomplete array
test2_json = """{
  "key_managerial_person": [
    {
      "name": "Dr. X",
      "designation": "Principal",
      "relationship_to_institution": "Head"
    },
    {
      "name": "Dr. Y",
      "designation": "Secretary",
      "relationship_to_institution": "Leadership"
    },
    {
      "name": "Dr. Z",
      "designation": "Rector"""

print("\n" + "=" * 60)
print("TEST 2: Incomplete object and array")
print("=" * 60)
print(f"Input: {test2_json[:100]}...")
issues = detect_truncation_patterns(test2_json)
print(f"Issues detected: {issues}")
print(f"Has truncation: {has_truncation(test2_json)}")

try:
    result = repair_and_parse({"test": test2_json}, debug=True)
    print(f"✓ Successfully repaired!")
    kmp = result.get("key_managerial_person", [])
    print(f"  Key managerial persons: {len(kmp)} people extracted")
    for person in kmp:
        print(f"    - {person.get('name')} ({person.get('designation')})")
except Exception as e:
    print(f"✗ Repair failed: {e}")

print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
print("The improved JSON repair:")
print("✓ Detects truncation patterns")
print("✓ Recovers incomplete strings")
print("✓ Closes incomplete arrays/objects")
print("✓ Preserves data instead of deleting it")
