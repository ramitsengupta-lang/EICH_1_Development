import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request


BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_REPORT_DIR = BASE_DIR / "output" / "report"

INSTITUTES = [
    {"name": "Loyola College", "city": "Chennai"},
    {"name": "Madras Christian College", "city": "Chennai"},
    {"name": "Stella Maris College", "city": "Chennai"},
    {"name": "Presidency College", "city": "Chennai"},
    {"name": "St. Joseph's College", "city": "Bengaluru"},
    {"name": "Christ University", "city": "Bengaluru"},
    {"name": "Mount Carmel College", "city": "Bengaluru"},
    {"name": "Jain University", "city": "Bengaluru"},
    {"name": "Osmania University", "city": "Hyderabad"},
    {"name": "St. Francis College for Women", "city": "Hyderabad"},
    {"name": "Nizam College", "city": "Hyderabad"},
    {"name": "Loyola Academy Degree and PG College", "city": "Hyderabad"},
    {"name": "Sri Venkateswara College", "city": "New Delhi"},
    {"name": "Lady Shri Ram College for Women", "city": "New Delhi"},
    {"name": "Hansraj College", "city": "New Delhi"},
    {"name": "Jesus and Mary College", "city": "New Delhi"},
    {"name": "St. Xavier's College", "city": "Mumbai"},
    {"name": "HR College of Commerce and Economics", "city": "Mumbai"},
    {"name": "St. Xavier's College", "city": "Kolkata"},
    {"name": "Scottish Church College", "city": "Kolkata"},
]

STATUS_IDLE = "Idle"
STATUS_RUNNING = "Running"
STATUS_COMPLETED = "Completed"
STATUS_FAILED = "Failed"

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)

state_lock = threading.Lock()
run_state = {
    "status": STATUS_IDLE,
    "logs": [],
    "last_request": None,
    "last_report_path": None,
    "last_exit_code": None,
    "run_started_at": None,
}


def append_log(message, level=None):
    clean_message = message.rstrip("\r\n")
    if not clean_message:
        clean_message = ""

    entry = {
        "message": clean_message,
        "level": level or classify_log_line(clean_message),
    }

    with state_lock:
        run_state["logs"].append(entry)


def classify_log_line(line):
    lowered = line.lower()

    if "[pipeline] failed" in lowered or "traceback" in lowered or lowered.startswith("error:"):
        return "error"
    if "[pipeline] ok" in lowered or "generated successfully" in lowered:
        return "success"
    if "warning" in lowered or "warn" in lowered:
        return "warning"
    if "[pipeline] running" in lowered or "pipeline started" in lowered or "report location" in lowered:
        return "info"
    if lowered.startswith("[cache]") or lowered.startswith("[system]"):
        return "info"

    return "output"


def resolve_report_path(raw_value):
    cleaned_value = raw_value.strip().strip('"')
    if not cleaned_value:
        return None
    candidate = Path(cleaned_value)
    if not candidate.is_absolute():
        candidate = (BASE_DIR / candidate).resolve()
    return candidate


def discover_latest_report(after_timestamp):
    if not OUTPUT_REPORT_DIR.exists():
        return None

    report_candidates = [
        path for path in OUTPUT_REPORT_DIR.glob("*.html")
        if path.is_file() and path.stat().st_mtime >= after_timestamp
    ]
    if not report_candidates:
        return None

    return max(report_candidates, key=lambda path: path.stat().st_mtime)


def open_report(report_path):
    if os.name == "nt":
        os.startfile(str(report_path))  # type: ignore[attr-defined]
    else:
        webbrowser.open(report_path.resolve().as_uri(), new=2)


def build_command(institution, city, debug):
    command = [
        sys.executable,
        "-u",
        "-m",
        "src.main.eich_main",
        "--institution",
        institution,
        "--city",
        city,
    ]

    if debug:
        command.append("--debug")

    return command


def set_state_for_new_run(institution, city, debug):
    with state_lock:
        run_state["status"] = STATUS_RUNNING
        run_state["logs"] = []
        run_state["last_exit_code"] = None
        run_state["last_report_path"] = None
        run_state["run_started_at"] = time.time()
        run_state["last_request"] = {
            "institution": institution,
            "city": city,
            "debug": debug,
        }


def execute_pipeline(institution, city, debug):
    set_state_for_new_run(institution, city, debug)

    try:
        command = build_command(institution, city, debug)
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"

        append_log("[SYSTEM] Starting Scan and Meet pipeline launcher", "info")
        append_log(f"[SYSTEM] Working directory: {BASE_DIR}", "info")
        append_log(
            f"[SYSTEM] Command: {' '.join(json.dumps(part) for part in command)}",
            "info",
        )

        report_path = None
        expect_report_path = False

        process = subprocess.Popen(
            command,
            cwd=str(BASE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            env=env,
            encoding="utf-8",
            errors="replace",
        )

        assert process.stdout is not None

        for raw_line in process.stdout:
            line = raw_line.rstrip("\r\n")
            append_log(line)

            if expect_report_path and line.strip():
                report_path = resolve_report_path(line)
                expect_report_path = False
                continue

            if line.strip().lower() == "report location:":
                expect_report_path = True

        exit_code = process.wait()

        if exit_code == 0 and report_path is None:
            run_started_at = time.time()
            with state_lock:
                if run_state["run_started_at"] is not None:
                    run_started_at = run_state["run_started_at"]
            report_path = discover_latest_report(run_started_at)

        with state_lock:
            run_state["last_exit_code"] = exit_code

        if exit_code == 0 and report_path and report_path.exists():
            with state_lock:
                run_state["status"] = STATUS_COMPLETED
                run_state["last_report_path"] = str(report_path)
            append_log(f"[SYSTEM] Final report: {report_path}", "success")
            try:
                open_report(report_path)
                append_log("[SYSTEM] Opened final report in the default browser", "success")
            except Exception as exc:
                append_log(f"[SYSTEM] Could not auto-open report: {exc}", "warning")
        else:
            with state_lock:
                run_state["status"] = STATUS_FAILED
                if report_path:
                    run_state["last_report_path"] = str(report_path)
            if exit_code == 0:
                append_log("[SYSTEM] Pipeline completed but no HTML report was found", "warning")
            else:
                append_log(f"[SYSTEM] Pipeline exited with code {exit_code}", "error")
    except Exception as exc:
        with state_lock:
            run_state["status"] = STATUS_FAILED
        append_log(f"[SYSTEM] Harness launcher failed: {exc}", "error")


@app.route("/")
def index():
    return render_template("scan_meet_harness.html", institutes=INSTITUTES)


@app.route("/api/status", methods=["GET"])
def get_status():
    with state_lock:
        payload = {
            "status": run_state["status"],
            "last_request": run_state["last_request"],
            "last_report_path": run_state["last_report_path"],
            "last_exit_code": run_state["last_exit_code"],
        }
    return jsonify(payload)


@app.route("/api/start-scan", methods=["POST"])
def start_scan():
    payload = request.get_json(silent=True) or {}
    institution = (payload.get("institution") or "").strip()
    city = (payload.get("city") or "").strip()
    debug = bool(payload.get("debug"))

    if not institution or not city:
        return jsonify({"status": "error", "message": "institution and city are required"}), 400

    with state_lock:
        if run_state["status"] == STATUS_RUNNING:
            return jsonify({"status": "error", "message": "A scan is already running"}), 409

    worker = threading.Thread(
        target=execute_pipeline,
        args=(institution, city, debug),
        daemon=True,
    )
    worker.start()

    return jsonify({"status": "ok"})


@app.route("/api/rerun-last", methods=["POST"])
def rerun_last():
    with state_lock:
        last_request = dict(run_state["last_request"] or {})
        current_status = run_state["status"]

    if current_status == STATUS_RUNNING:
        return jsonify({"status": "error", "message": "A scan is already running"}), 409
    if not last_request:
        return jsonify({"status": "error", "message": "No previous scan available"}), 400

    worker = threading.Thread(
        target=execute_pipeline,
        args=(
            last_request["institution"],
            last_request["city"],
            last_request.get("debug", False),
        ),
        daemon=True,
    )
    worker.start()

    return jsonify({"status": "ok"})


@app.route("/api/open-last-report", methods=["POST"])
def open_last_report():
    with state_lock:
        report_path = run_state["last_report_path"]

    if not report_path:
        return jsonify({"status": "error", "message": "No report available yet"}), 400

    path = Path(report_path)
    if not path.exists():
        return jsonify({"status": "error", "message": "Saved report path no longer exists"}), 404

    try:
        open_report(path)
        append_log(f"[SYSTEM] Re-opened report: {path}", "info")
        return jsonify({"status": "ok", "report_path": str(path)})
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/api/log-stream", methods=["GET"])
def log_stream():
    def event_stream():
        next_index = 0

        while True:
            with state_lock:
                logs = run_state["logs"][next_index:]
                status = run_state["status"]
                report_path = run_state["last_report_path"]

            if logs:
                for entry in logs:
                    next_index += 1
                    yield f"data: {json.dumps(entry)}\n\n"
            else:
                heartbeat = {
                    "message": "",
                    "level": "heartbeat",
                    "status": status,
                    "report_path": report_path,
                }
                yield f"data: {json.dumps(heartbeat)}\n\n"
                time.sleep(0.75)

    return Response(event_stream(), mimetype="text/event-stream")


def main():
    host = "127.0.0.1"
    port = 5050
    url = f"http://{host}:{port}"

    threading.Timer(1.0, lambda: webbrowser.open(url, new=2)).start()

    print(f"Scan and Meet harness available at {url}")
    app.run(host=host, port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
