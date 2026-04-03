"""
EICH SYSTEM
STEP 12 — API Server

Purpose
-------
Expose the EICH pipeline as a REST API.

The API server does not execute the pipeline itself.
Instead it calls the main orchestrator (STEP 13).
"""

from flask import Flask, request, jsonify

from src.main.eich_main import run_pipeline

app = Flask(__name__)


@app.route("/generate-report", methods=["POST"])
def generate_report():
    """
    Generate EICH report for an institution.
    """

    request_data = request.json

    institution_name = request_data.get("institution_name")
    city = request_data.get("city")

    if not institution_name or not city:
        return jsonify({
            "status": "error",
            "message": "institution_name and city are required"
        }), 400

    try:

        run_pipeline(
            institution_name=institution_name,
            city=city
        )

        return jsonify({
            "status": "success",
            "message": "Report generation started"
        })

    except Exception as e:

        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route("/health", methods=["GET"])
def health_check():
    """
    API health check.
    """

    return jsonify({
        "status": "EICH API running"
    })


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )