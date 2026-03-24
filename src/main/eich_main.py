"""
EICH MAIN ORCHESTRATOR (FINAL STABLE VERSION)

Pipeline:
Identify → Disambiguate → Normalize → Cache → Extract → Repair
→ Validate → Score → Report → Dashboard
"""

import argparse
import json
import sys
import os
from pathlib import Path
from datetime import datetime


# -------------------------------------------------
# IMPORTS
# -------------------------------------------------

from src.ai_engine.ai_identifier import identify_institution
from src.ai_engine.entity_disambiguator import disambiguate_entity

from src.utils.institution_normalizer import generate_institution_key

from src.ai_engine.cache_manager import (
    check_cache,
    load_cache,
    save_cache,
    is_cache_valid,
)

from src.ai_engine.ai_extractor import extract_institution_data
from src.ai_engine.json_repair import repair_and_parse

# ✅ FIXED IMPORT
from src.validation.validator import validate_data

from src.scoring_engine.eich_scoring_engine import compute_final_score

from src.reporting_engine.report_builder import build_report
from src.reporting_engine.dashboard_renderer import render_dashboard


# -------------------------------------------------
# DEBUG SETUP
# -------------------------------------------------

DEBUG_DIR = Path("data/debug")
DEBUG_DIR.mkdir(parents=True, exist_ok=True)


def save_debug(stage, data):
    """Save intermediate data"""

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = DEBUG_DIR / f"{stage}_{timestamp}.json"

    try:
        with open(path, "w", encoding="utf-8") as f:
            if isinstance(data, str):
                f.write(data)
            else:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    except Exception:
        pass


# -------------------------------------------------
# STAGE WRAPPER
# -------------------------------------------------

def run_stage(stage_name, func, *args, debug=False, **kwargs):

    print(f"\n[PIPELINE] Running: {stage_name}")

    try:
        result = func(*args, debug=debug, **kwargs)

        if debug:
            save_debug(stage_name.replace(" ", "_").lower(), result)

        print(f"[PIPELINE] OK {stage_name} completed")

        return result

    except Exception as e:
        import traceback

        print(f"[PIPELINE] FAILED {stage_name}")
        print("Error:", str(e))
        print("\nFULL TRACEBACK:\n")
        traceback.print_exc()

        sys.exit(1)


# -------------------------------------------------
# MAIN PIPELINE
# -------------------------------------------------

def run_pipeline(institution_name, city, debug=False):

    start_time = datetime.now()

    print("\n====================================")
    print("EICH PIPELINE STARTED")
    print("Institution:", institution_name)
    print("City:", city)
    print("====================================")

    # STEP 1 — Identify
    institution = run_stage(
        "Institution Identification",
        identify_institution,
        institution_name,
        city,
        debug=debug,
    )

    # STEP 2 — Disambiguate
    institution = run_stage(
        "Entity Disambiguation",
        disambiguate_entity,
        institution,
        city,
        debug=debug,
    )

    # STEP 3 — Normalize
    institution_key = run_stage(
        "Institution Normalization",
        generate_institution_key,
        institution,
        debug=debug,
    )

    # STEP 4 — Cache - Temorarily disabled for testing on 19th Mar 2026
    if False:

        print("[CACHE] Using cached data")

        payload = load_cache(institution_key)
        extracted_data = payload["data"]

    else:

        # STEP 5 — AI Extraction
        ai_response = run_stage(
            "AI Extraction",
            extract_institution_data,
            institution,
            debug=debug,
        )

        # STEP 6 — JSON Repair
        extracted_data = run_stage(
            "JSON Repair",
            repair_and_parse,
            ai_response,
            debug=debug,
        )

        save_cache(institution_key, extracted_data)

    # STEP 7 — Validation
    validated_data = run_stage(
        "Schema Validation",
        validate_data,
        extracted_data,
        debug=debug,
    )

    # STEP 8 — Scoring
    score_result = run_stage(
        "EICH Scoring",
        compute_final_score,
        validated_data,
        debug=debug,
    )

    # STEP 9 — Report Builder
    report_json = run_stage(
        "Report Builder",
        build_report,
        validated_data,
        score_result,
        debug=debug,
    )

    # Save debug report JSON
    if debug:
        os.makedirs("output/debug", exist_ok=True)
        with open(
            "output/debug/report_builder_output.json",
            "w",
            encoding="utf-8",
        ) as f:
            json.dump(report_json, f, indent=2)

    # STEP 10 — Dashboard
    html_path = run_stage(
        "Dashboard Renderer",
        render_dashboard,
        report_json,
        debug=False,
    )

    print("\n-------------------------------------")
    print("EICH REPORT GENERATED SUCCESSFULLY")
    print("-------------------------------------")
    print("Report location:")
    print(html_path)

    end_time = datetime.now()
    print("\nPipeline runtime:", end_time - start_time)


# -------------------------------------------------
# CLI
# -------------------------------------------------

def main():

    parser = argparse.ArgumentParser(description="Run EICH Pipeline")

    parser.add_argument("--institution", required=True)
    parser.add_argument("--city", required=True)
    parser.add_argument("--debug", action="store_true")

    args = parser.parse_args()

    run_pipeline(
        institution_name=args.institution,
        city=args.city,
        debug=args.debug,
    )


if __name__ == "__main__":
    main()