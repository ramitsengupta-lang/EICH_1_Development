# VERIFY:
# 1. Double-click EICH_Start_Testing.bat - browser opens at localhost:5050
# 2. Select any institute, click SCAN - Updator Screen shows live log output
# 3. On completion, "Open Last Report" button activates and opens the HTML report
# 4. CLI still works: python -m src.main.eich_main --institution "Loyola College" --city "Chennai" --debug

import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path
from urllib import error, parse, request as urlrequest

try:
    from flask import Flask, jsonify, request
except ImportError:
    print("Flask is not installed. Install it with: python -m pip install flask")
    sys.exit(1)


PROJECT_ROOT = Path(__file__).resolve().parent
CACHE_DIR = PROJECT_ROOT / "data" / "cache" / "institutions"
LOG_PATH = PROJECT_ROOT / "logs" / "system_logs" / "eich_frontend_validation.log"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

CITY_OPTIONS = ["Bengaluru", "Chennai", "Cochin", "Delhi", "Hyderabad", "Kolkata", "Mumbai"]
CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "madras": "Chennai",
    "chennai": "Chennai",
    "kochi": "Cochin",
    "cochin": "Cochin",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "hyderabad": "Hyderabad",
    "calcutta": "Kolkata",
    "kolkata": "Kolkata",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
}

TTL = timedelta(days=30)
MIN_CONFIDENCE = 0.78
RATE_LIMIT_WINDOW = 60
RATE_LIMIT_MAX = 20
TIMEOUT = 10
RETRY_DELAYS = (0.0, 0.8, 1.8, 3.0)
NOMINATIM_MIN_INTERVAL = 1.1
VALIDATOR_CACHE_VERSION = "v4"

FORMAT_ERROR = "Scan cannot be performed because the institute name format is invalid."
NOT_FOUND = "Scan cannot be performed because this institute could not be verified."
CITY_UNRESOLVED = "Scan cannot be performed because institute city could not be confidently resolved by verifier. Please retry."
UNAVAILABLE = "Scan cannot be performed right now because institute verification service is unavailable. Please try again."

ALLOWED_NAME = re.compile(r"^[A-Za-z0-9 ',&\-\.\(\)]+$")
BAD_CHARS = re.compile(r"[\x00-\x1f\x7f<>;=`\[\]{}\\|~$%^:\"/@!?*#_+]")
BAD_TOKENS = re.compile(r"\b(script|select|union|drop|insert|delete|update|cmd|powershell|curl|wget|http|www)\b", re.I)
INSTITUTE_WORD = re.compile(r"\b(college|university|institute|school|academy|campus|polytechnic|degree)\b", re.I)
REPORT_PATH = re.compile(r"([A-Za-z]:\\[^\r\n]*?\.html|output[\\/][^\r\n]*?\.html|[^\s\"']+\.html)")
STOPWORDS = {"of", "and", "the", "for", "in", "to"}

CITY_LOCALITY_ALIASES = {
    "ernakulam": "Cochin",
    "kochi": "Cochin",
    "kalamassery": "Cochin",
    "thevara": "Cochin",
    "thrippunithura": "Cochin",
    "tripunithura": "Cochin",
    "kanchipuram": "Chennai",
    "kancheepuram": "Chennai",
    "chengalpattu": "Chennai",
    "tambaram": "Chennai",
    "secunderabad": "Hyderabad",
    "rangareddy": "Hyderabad",
    "medchal": "Hyderabad",
    "thane": "Mumbai",
    "navi mumbai": "Mumbai",
    "howrah": "Kolkata",
    "new delhi": "Delhi",
    "kattankulathur": "Chennai",
    "sriperumbudur": "Chennai",
    "potheri": "Chennai",
    "saligramam": "Chennai",
    "adyar": "Chennai",
    "vile parle": "Mumbai",
    "churchgate": "Mumbai",
    "matunga": "Mumbai",
    "powai": "Mumbai",
    "bidhannagar": "Kolkata",
    "salt lake": "Kolkata",
    "gachibowli": "Hyderabad",
}

JOBS = {}
JOBS_LOCK = threading.Lock()
RATE_STATE = {}
RATE_LOCK = threading.Lock()
NOMINATIM_LOCK = threading.Lock()
LAST_NOMINATIM_CALL = 0.0
LOCAL_CACHE_STATE = None

logger = logging.getLogger("eich_frontend_validation")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)

app = Flask(__name__)


def clean_text(value):
    return re.sub(r"\s+", " ", (value or "").strip())


def normalize_name(value):
    lowered = clean_text(value).lower()
    lowered = re.sub(r"\bst[.]?\b", "saint", lowered)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", lowered)).strip()


def meaningful_tokens(value):
    return [token for token in normalize_name(value).split() if token and token not in STOPWORDS and len(token) > 1]


def trimmed_institute_name(institute_name, city):
    tokens = meaningful_tokens(institute_name)
    selected_city = normalize_city(city)
    while tokens:
        trailing = " ".join(tokens[-2:]) if len(tokens) >= 2 else tokens[-1]
        mapped = resolve_city_from_text(trailing) or resolve_city_from_text(tokens[-1])
        if mapped and mapped == selected_city:
            tokens = tokens[:-2] if len(tokens) >= 2 and resolve_city_from_text(trailing) == selected_city else tokens[:-1]
            continue
        break
    return " ".join(tokens)


def normalize_city(value):
    return CITY_ALIASES.get(clean_text(value).lower())


def resolve_city_from_text(value):
    cleaned = clean_text(value).lower()
    if not cleaned:
        return None

    alias_match = CITY_ALIASES.get(cleaned)
    if alias_match:
        return alias_match

    normalized_fragment = re.sub(r"[^a-z0-9]+", " ", cleaned).strip()
    if not normalized_fragment:
        return None

    locality_match = CITY_LOCALITY_ALIASES.get(normalized_fragment)
    if locality_match:
        return locality_match

    for locality, canonical in CITY_LOCALITY_ALIASES.items():
        if locality in normalized_fragment:
            return canonical

    return None


def city_matches(selected_city, candidate_city):
    return bool(selected_city and candidate_city and selected_city == candidate_city)


def load_local_cache_state():
    global LOCAL_CACHE_STATE
    if LOCAL_CACHE_STATE is not None:
        return LOCAL_CACHE_STATE

    entries = []
    for path in CACHE_DIR.glob("*.json"):
        if len(path.stem) == 40:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue

        profile = payload.get("data", {}).get("institution_profile", {})
        institute_name = clean_text(profile.get("institution_name"))
        city = resolve_city_from_text(profile.get("city"))
        if institute_name:
            entries.append(
                {
                    "canonical": institute_name,
                    "normalized_name": normalize_name(institute_name),
                    "city": city,
                }
            )

    LOCAL_CACHE_STATE = entries
    return LOCAL_CACHE_STATE


def local_cache_verify(institute_name, city):
    requested = trimmed_institute_name(institute_name, city) or normalize_name(institute_name)
    selected_city = normalize_city(city)
    requested_tokens = set(requested.split())
    best = None

    for entry in load_local_cache_state():
        similarity = SequenceMatcher(None, requested, entry["normalized_name"]).ratio()
        entry_tokens = set(meaningful_tokens(entry["canonical"]))
        common = len(requested_tokens & entry_tokens)
        overlap = common / max(1, len(requested_tokens))
        precision = common / max(1, len(entry_tokens))
        f1 = 0.0 if not (overlap + precision) else 2 * overlap * precision / (overlap + precision)
        score = max(similarity, f1)
        if requested == entry["normalized_name"]:
            score = max(score, 0.93)
        if city_matches(selected_city, entry["city"]):
            score += 0.08

        candidate = {
            "canonical": entry["canonical"],
            "matched_city": entry["city"],
            "confidence": round(min(1.0, score), 3),
            "similarity": similarity,
            "overlap": overlap,
            "precision": precision,
            "exact": requested == entry["normalized_name"],
        }

        if best is None or candidate["confidence"] > best["confidence"]:
            best = candidate

    if not best:
        return None
    if not best["exact"] and best["overlap"] < 0.75 and best["precision"] < 0.75 and best["similarity"] < 0.86:
        return None
    if best["confidence"] < MIN_CONFIDENCE:
        return None
    return result(
        True,
        "verified",
        "Institute verified. Scan is ready.",
        canonical=best["canonical"],
        matched_city=best["matched_city"],
        confidence=best["confidence"],
    )


def result(valid, reason_code, user_message, canonical=None, matched_city=None, confidence=0.0, cache_hit=False):
    return {
        "valid": valid,
        "reason_code": reason_code,
        "user_message": user_message,
        "canonical_institute_name": canonical,
        "matched_city": matched_city,
        "confidence": round(float(confidence), 3),
        "cache_hit": cache_hit,
    }


def log_validation(ip_address, institute_name, city, validation_result, source):
    logger.info(
        "ip=%s source=%s institute=%r city=%r valid=%s reason=%s matched_city=%r confidence=%s",
        ip_address,
        source,
        institute_name,
        city,
        validation_result.get("valid"),
        validation_result.get("reason_code"),
        validation_result.get("matched_city"),
        validation_result.get("confidence"),
    )


def cache_file(institute_name, city):
    key = f"{VALIDATOR_CACHE_VERSION}::{normalize_name(institute_name)}::{normalize_city(city) or clean_text(city).lower()}"
    return CACHE_DIR / f"validator_{hashlib.sha1(key.encode('utf-8')).hexdigest()}.json"


def load_cache(institute_name, city):
    path = cache_file(institute_name, city)
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            cached_at = datetime.fromisoformat(payload["cached_at"])
        except Exception:
            return None

        if datetime.now(timezone.utc) - cached_at > TTL:
            return None

        cached = payload.get("result") or {}
        # Reuse only positive cache so stale negatives do not repeatedly block valid rows.
        if cached.get("valid") and cached.get("reason_code") == "verified":
            cached["cache_hit"] = True
            return cached
    return None


def save_cache(institute_name, city, validation_result):
    if not (validation_result.get("valid") and validation_result.get("reason_code") == "verified"):
        return

    cache_file(institute_name, city).write_text(
        json.dumps(
            {
                "cached_at": datetime.now(timezone.utc).isoformat(),
                "normalized_institute_name": normalize_name(institute_name),
                "normalized_city": normalize_city(city),
                "result": validation_result,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def safety_check(institute_name, city):
    cleaned = clean_text(institute_name)
    if normalize_city(city) not in CITY_OPTIONS:
        return result(False, "city_unresolved", CITY_UNRESOLVED)
    if len(cleaned) < 3 or len(cleaned) > 120:
        return result(False, "invalid_format", FORMAT_ERROR)
    if not ALLOWED_NAME.fullmatch(cleaned):
        return result(False, "invalid_format", FORMAT_ERROR)
    if BAD_CHARS.search(cleaned) or BAD_TOKENS.search(cleaned):
        return result(False, "invalid_format", FORMAT_ERROR)
    if not re.search(r"[A-Za-z]", cleaned) or re.fullmatch(r"[0-9 .&'()\-]+", cleaned):
        return result(False, "invalid_format", FORMAT_ERROR)
    return None


def allow_rate(ip_address):
    now = time.time()
    with RATE_LOCK:
        recent = [stamp for stamp in RATE_STATE.get(ip_address, []) if now - stamp < RATE_LIMIT_WINDOW]
        if len(recent) >= RATE_LIMIT_MAX:
            RATE_STATE[ip_address] = recent
            return False
        recent.append(now)
        RATE_STATE[ip_address] = recent
        return True


def nominatim_search(query):
    params = parse.urlencode(
        {"q": query, "format": "jsonv2", "addressdetails": 1, "namedetails": 1, "countrycodes": "in", "limit": 5}
    )
    req = urlrequest.Request(
        f"https://nominatim.openstreetmap.org/search?{params}",
        headers={"User-Agent": "EICH-Frontend-Validator/1.0 (local testing)", "Accept": "application/json"},
    )
    for delay in RETRY_DELAYS:
        if delay:
            time.sleep(delay)
        try:
            with NOMINATIM_LOCK:
                global LAST_NOMINATIM_CALL
                wait_time = NOMINATIM_MIN_INTERVAL - (time.time() - LAST_NOMINATIM_CALL)
                if wait_time > 0:
                    time.sleep(wait_time)
                with urlrequest.urlopen(req, timeout=TIMEOUT) as response:
                    LAST_NOMINATIM_CALL = time.time()
                    return json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            if exc.code in {429, 500, 502, 503, 504}:
                continue
            raise RuntimeError("verification_service_unavailable")
        except (error.URLError, TimeoutError, json.JSONDecodeError):
            continue
    raise RuntimeError("verification_service_unavailable")


def candidate_city(candidate):
    address = candidate.get("address") or {}
    for key in ("city", "town", "municipality", "county", "state_district", "village", "suburb", "state"):
        normalized = resolve_city_from_text(address.get(key))
        if normalized:
            return normalized
    for part in [chunk.strip() for chunk in (candidate.get("display_name") or "").split(",")]:
        normalized = resolve_city_from_text(part)
        if normalized:
            return normalized
    return None


def candidate_name(candidate):
    namedetails = candidate.get("namedetails") or {}
    address = candidate.get("address") or {}
    for key in ("name", "official_name", "short_name"):
        if namedetails.get(key):
            return clean_text(namedetails[key])
    for key in ("college", "university", "school", "amenity", "building"):
        if address.get(key):
            return clean_text(address[key])
    display_name = candidate.get("display_name") or ""
    return clean_text(display_name.split(",")[0] if display_name else "")


def score_candidate(institute_name, selected_city, candidate):
    requested = trimmed_institute_name(institute_name, selected_city) or normalize_name(institute_name)
    requested_tokens = set(requested.split())
    best_name = candidate_name(candidate)
    normalized_best = normalize_name(best_name)
    normalized_display = normalize_name(candidate.get("display_name") or "")
    similarity = max(
        SequenceMatcher(None, requested, normalized_best).ratio(),
        SequenceMatcher(None, requested, normalized_display).ratio(),
    )
    candidate_tokens = set(meaningful_tokens(best_name)) or set(meaningful_tokens(candidate.get("display_name") or ""))
    common = len(requested_tokens & candidate_tokens)
    overlap = common / max(1, len(requested_tokens))
    precision = common / max(1, len(candidate_tokens))
    f1 = 0.0 if not (overlap + precision) else 2 * overlap * precision / (overlap + precision)
    exact = requested == normalized_best
    matched_city = candidate_city(candidate)
    confidence = max(similarity, f1)
    if exact:
        confidence = max(confidence, 0.9)
    if INSTITUTE_WORD.search((candidate.get("display_name") or "") + " " + best_name):
        confidence += 0.05
    city_match = city_matches(selected_city, matched_city)
    if city_match:
        confidence += 0.2
    elif matched_city:
        confidence -= 0.08
    return {
        "canonical": best_name or clean_text(institute_name),
        "matched_city": matched_city,
        "confidence": min(1.0, round(confidence, 3)),
        "exact": exact,
        "overlap": round(overlap, 3),
        "precision": round(precision, 3),
        "city_match": city_match,
        "similarity": round(similarity, 3),
    }


def live_verify(institute_name, city):
    selected_city = normalize_city(city)
    local_result = local_cache_verify(institute_name, city)
    if local_result and local_result.get("valid"):
        return local_result

    candidates = []
    seen = set()
    for query in (f"{institute_name}, {selected_city}, India", f"{institute_name}, India"):
        for candidate in nominatim_search(query):
            place_id = candidate.get("place_id")
            if place_id in seen:
                continue
            seen.add(place_id)
            candidates.append(candidate)
    if not candidates:
        return result(False, "institute_not_found", NOT_FOUND)

    scored = [score_candidate(institute_name, selected_city, candidate) for candidate in candidates]
    in_city = [item for item in scored if item["city_match"]]
    if in_city:
        best = max(in_city, key=lambda item: (item["exact"], item["confidence"], item["overlap"]))
    else:
        best = max(scored, key=lambda item: (item["exact"], item["confidence"], item["overlap"]))

    if best["confidence"] < MIN_CONFIDENCE:
        return result(False, "institute_not_found", NOT_FOUND, confidence=best["confidence"])
    if not best["exact"] and best["overlap"] < 0.75 and best["precision"] < 0.75 and best["similarity"] < 0.86:
        return result(False, "institute_not_found", NOT_FOUND, confidence=best["confidence"])

    return result(
        True,
        "verified",
        "Institute verified. Scan is ready.",
        canonical=best["canonical"],
        matched_city=best["matched_city"],
        confidence=best["confidence"],
    )


def validate_request(institute_name, city, ip_address, use_rate_limit=True):
    safe = safety_check(institute_name, city)
    if safe:
        log_validation(ip_address, institute_name, city, safe, "safety")
        return safe, 400
    if use_rate_limit and not allow_rate(ip_address):
        limited = result(False, "verification_unavailable", UNAVAILABLE)
        log_validation(ip_address, institute_name, city, limited, "rate_limit")
        return limited, 429
    cached = load_cache(institute_name, city)
    if cached:
        log_validation(ip_address, institute_name, city, cached, "cache")
        return cached, 200
    try:
        verified = live_verify(institute_name, city)
        save_cache(institute_name, city, verified)
        log_validation(ip_address, institute_name, city, verified, "live")
        return verified, 200
    except RuntimeError:
        fallback = local_cache_verify(institute_name, city)
        if fallback:
            log_validation(ip_address, institute_name, city, fallback, "local_fallback")
            return fallback, 200
        unavailable = result(False, "verification_unavailable", UNAVAILABLE)
        log_validation(ip_address, institute_name, city, unavailable, "unavailable")
        return unavailable, 503


def append_line(job_id, line):
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id]["lines"].append(line.rstrip("\r\n"))


def mark_done(job_id, report_path):
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id]["done"] = True
            JOBS[job_id]["report_path"] = report_path


def extract_report_path(lines):
    for line in lines[-10:]:
        if "Report saved to" in line or ".html" in line:
            match = REPORT_PATH.search(line)
            if match:
                path = Path(match.group(1).strip().strip('"'))
                if not path.is_absolute():
                    path = (PROJECT_ROOT / path).resolve()
                return str(path)
    return None


def run_pipeline_job(job_id, institution_name, city, debug_enabled):
    command = [sys.executable, "-u", "-m", "src.main.eich_main", "--institution", institution_name, "--city", city]
    if debug_enabled:
        command.append("--debug")
    append_line(job_id, f"[INFO] Starting job {job_id}")
    append_line(job_id, f"[INFO] Running command: {' '.join(json.dumps(part) for part in command)}")
    try:
        process = subprocess.Popen(
            command,
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
        )
        assert process.stdout is not None
        for raw_line in process.stdout:
            append_line(job_id, raw_line)
        exit_code = process.wait()
        with JOBS_LOCK:
            snapshot = list(JOBS[job_id]["lines"])
        report_path = extract_report_path(snapshot)
        append_line(job_id, "[SUCCESS] Pipeline finished successfully" if exit_code == 0 else f"[ERROR] Pipeline exited with code {exit_code}")
        if report_path:
            append_line(job_id, f"[SUCCESS] Report detected at {report_path}")
        mark_done(job_id, report_path)
    except Exception as exc:
        append_line(job_id, f"[CRITICAL] Launcher failed: {exc}")
        mark_done(job_id, None)


def page_html():
    city_html = "".join(f'<option value="{city}">{city}</option>' for city in CITY_OPTIONS)
    template = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>EICH Local Testing Console</title>
<style>
body{margin:0;background:#050505;color:#f5f5f5;font-family:Arial,Helvetica,sans-serif}.wrap{max-width:1120px;margin:0 auto;padding:24px}.card{background:#0d0d0d;border:1px solid #262626;border-radius:14px;padding:20px;box-shadow:0 10px 30px rgba(0,0,0,.35)}h1{margin:0 0 18px;font-size:28px;color:#fff}.grid{display:grid;grid-template-columns:2fr 1fr;gap:16px;margin-bottom:14px}label{display:block;font-size:14px;margin-bottom:8px;color:#d4d4d4}input[type=text],select{width:100%;padding:14px;border-radius:10px;border:1px solid #3a3a3a;background:#141414;color:#fff;font-size:16px;box-sizing:border-box}input.valid,select.valid{border-color:#22c55e}input.invalid,select.invalid{border-color:#ef4444}.field-message{min-height:22px;margin-top:6px;font-size:13px;color:#9ca3af}.field-message.error{color:#fca5a5}.field-message.success{color:#86efac}.field-message.info{color:#93c5fd}.row{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}.scan-btn{background:#17a34a;color:#fff;border:none;border-radius:10px;padding:14px 22px;font-size:18px;font-weight:700;cursor:pointer;min-width:180px}.scan-btn:disabled{opacity:.55;cursor:not-allowed}.btn{background:#1e1e1e;color:#fff;border:1px solid #3a3a3a;border-radius:10px;padding:12px 18px;font-size:15px;cursor:pointer}.btn:disabled{opacity:.45;cursor:not-allowed}.check{display:inline-flex;align-items:center;gap:8px;color:#e5e5e5}.status{margin-bottom:12px;color:#bbb;font-size:14px}.terminal-title{font-size:16px;font-weight:700;margin:18px 0 10px}.terminal{width:100%;min-height:400px;max-height:560px;overflow-y:auto;background:#000;border:1px solid #2b2b2b;border-radius:12px;padding:16px;box-sizing:border-box;font-family:Consolas,"Courier New",monospace;white-space:pre-wrap;color:#e5e7eb}.log-line{display:block;margin-bottom:2px}.log-error{color:#ef4444}.log-warning{color:#facc15}.log-success{color:#22c55e}.log-normal{color:#e5e7eb}@media (max-width:760px){.grid{grid-template-columns:1fr}}
</style></head><body><div class="wrap"><div class="card"><h1>EICH - Scan & Meet | Local Testing Console</h1><div class="grid"><div><label for="institutionName">Institute Name</label><input id="institutionName" type="text" maxlength="120" placeholder="Enter institute name"><div id="institutionMessage" class="field-message"></div></div><div><label for="citySelect">City</label><select id="citySelect" required><option value="">Select city</option>__CITY_HTML__</select><div id="cityMessage" class="field-message"></div></div></div><div class="row"><label class="check" for="debug"><input id="debug" type="checkbox" checked><span>Debug Mode</span></label></div><div class="row"><button id="scanBtn" class="scan-btn" data-running="false" disabled>SCAN</button><button id="clearBtn" class="btn">Clear Screen</button><button id="openBtn" class="btn" disabled>Open Last Report</button><button id="rerunBtn" class="btn">Rerun Last</button></div><div class="status" id="statusText">Status: Waiting for institute verification</div><div class="terminal-title">Updator Screen</div><div id="terminal" class="terminal"></div></div></div>
<script>
const cityOptions=__CITY_JSON__;const instituteInput=document.getElementById("institutionName");const citySelect=document.getElementById("citySelect");const debugCheckbox=document.getElementById("debug");const scanBtn=document.getElementById("scanBtn");const clearBtn=document.getElementById("clearBtn");const openBtn=document.getElementById("openBtn");const rerunBtn=document.getElementById("rerunBtn");const terminal=document.getElementById("terminal");const statusText=document.getElementById("statusText");const institutionMessage=document.getElementById("institutionMessage");const cityMessage=document.getElementById("cityMessage");let lastJobId=null,lastReportPath=null,lastPayload=null,renderedCount=0,pollTimer=null,validationRequestId=0;let validationState={valid:false,pending:false};function setFieldState(field,messageEl,kind,message){field.classList.remove("valid","invalid");messageEl.className="field-message";messageEl.textContent=message||"";if(kind==="success"){field.classList.add("valid");messageEl.classList.add("success")}else if(kind==="error"){field.classList.add("invalid");messageEl.classList.add("error")}else if(kind==="info"){messageEl.classList.add("info")}}function lineClass(line){const upper=line.toUpperCase();if(upper.includes("[ERROR]")||upper.includes("[CRITICAL]"))return"log-error";if(upper.includes("[WARNING]"))return"log-warning";if(upper.includes("[SUCCESS]")||upper.includes("COMPLETE"))return"log-success";return"log-normal"}function appendLines(lines){for(const line of lines){const span=document.createElement("span");span.className="log-line "+lineClass(line);span.textContent=line;terminal.appendChild(span)}terminal.scrollTop=terminal.scrollHeight}function updateScanAvailability(){const hasInputs=instituteInput.value.trim().length>=3&&cityOptions.includes(citySelect.value);const running=scanBtn.dataset.running==="true";scanBtn.disabled=running||validationState.pending||!validationState.valid||!hasInputs}function setRunning(running){scanBtn.dataset.running=running?"true":"false";scanBtn.textContent=running?"Running...":"SCAN";if(running)statusText.textContent="Status: Running";updateScanAvailability()}async function validateInstitute(showMessages=true){const institute_name=instituteInput.value.trim().replace(/\\s+/g," ");const city=citySelect.value;validationRequestId+=1;const requestId=validationRequestId;validationState={valid:false,pending:true};updateScanAvailability();if(!institute_name){validationState.pending=false;if(showMessages)setFieldState(instituteInput,institutionMessage,"info","Enter an institute name to verify.");setFieldState(citySelect,cityMessage,"","");statusText.textContent="Status: Waiting for institute verification";updateScanAvailability();return false}if(!city){validationState.pending=false;if(showMessages)setFieldState(citySelect,cityMessage,"error","Please select a city before scanning.");statusText.textContent="Status: Select a city to continue";updateScanAvailability();return false}if(showMessages){setFieldState(instituteInput,institutionMessage,"info","Verifying institute...");setFieldState(citySelect,cityMessage,"info","Preparing scan context...")}statusText.textContent="Status: Validating institute";try{const response=await fetch("/validate_institute",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({institute_name,city})});const data=await response.json();if(requestId!==validationRequestId)return false;validationState={valid:Boolean(data.valid),pending:false};if(data.valid){const sourceText=data.cache_hit?"Verified from cache.":"Live verification passed.";setFieldState(instituteInput,institutionMessage,"success",`${sourceText} ${data.user_message}`);setFieldState(citySelect,cityMessage,"success",`Verification confidence: ${data.confidence}`);statusText.textContent="Status: Verified and ready to scan"}else{setFieldState(instituteInput,institutionMessage,"error",data.user_message||"Verification failed.");setFieldState(citySelect,cityMessage,"error",data.matched_city?`Candidate city: ${data.matched_city}`:"City confirmation skipped.");statusText.textContent="Status: Scan blocked by validation"}}catch(error){if(requestId!==validationRequestId)return false;validationState={valid:false,pending:false};setFieldState(instituteInput,institutionMessage,"error","Scan cannot be performed right now because institute verification service is unavailable. Please try again.");setFieldState(citySelect,cityMessage,"error","Verification service unavailable.");statusText.textContent="Status: Validation service unavailable"}updateScanAvailability();return validationState.valid}async function pollLogs(){if(!lastJobId)return;const response=await fetch("/stream/"+encodeURIComponent(lastJobId));const data=await response.json();appendLines(data.lines.slice(renderedCount));renderedCount=data.lines.length;if(data.done){clearInterval(pollTimer);pollTimer=null;setRunning(false);statusText.textContent=data.report_path?"Status: Complete":"Status: Complete (report not detected)";if(data.report_path){lastReportPath=data.report_path;openBtn.disabled=false}}}async function startRun(payload){const ready=await validateInstitute(true);if(!ready)return;lastPayload=payload;lastReportPath=null;openBtn.disabled=true;renderedCount=0;terminal.innerHTML="";setRunning(true);const response=await fetch("/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});const data=await response.json();if(!response.ok){setRunning(false);appendLines(["[ERROR] "+(data.error||"Scan start failed")]);statusText.textContent="Status: Failed to start scan";return}lastJobId=data.job_id;appendLines(["[INFO] Job queued: "+lastJobId]);if(pollTimer)clearInterval(pollTimer);pollTimer=setInterval(()=>{pollLogs().catch((error)=>{clearInterval(pollTimer);pollTimer=null;setRunning(false);appendLines(["[CRITICAL] Polling failed: "+error.message]);statusText.textContent="Status: Failed"})},500)}instituteInput.addEventListener("blur",()=>{validateInstitute(true)});citySelect.addEventListener("change",()=>{validateInstitute(true)});instituteInput.addEventListener("input",()=>{validationState={valid:false,pending:false};setFieldState(instituteInput,institutionMessage,"info","Institute name changed. Blur to verify.");setFieldState(citySelect,cityMessage,"","");statusText.textContent="Status: Waiting for institute verification";updateScanAvailability()});scanBtn.addEventListener("click",()=>{startRun({institution_name:instituteInput.value.trim().replace(/\\s+/g," "),city:citySelect.value,debug:debugCheckbox.checked})});clearBtn.addEventListener("click",()=>{terminal.innerHTML="";renderedCount=0});openBtn.addEventListener("click",async()=>{if(lastReportPath)await fetch("/open_report?path="+encodeURIComponent(lastReportPath))});rerunBtn.addEventListener("click",()=>{if(lastPayload)startRun(lastPayload)});updateScanAvailability();
</script></body></html>"""
    return template.replace("__CITY_HTML__", city_html).replace("__CITY_JSON__", json.dumps(CITY_OPTIONS))


@app.get("/")
def index():
    return page_html()


@app.post("/validate_institute")
def validate_institute():
    payload = request.get_json(silent=True) or {}
    institute_name = clean_text(payload.get("institute_name"))
    city = clean_text(payload.get("city"))
    validation_result, status_code = validate_request(institute_name, city, request.remote_addr or "127.0.0.1", use_rate_limit=True)
    return jsonify(validation_result), status_code


@app.post("/run")
def run_job():
    payload = request.get_json(silent=True) or {}
    institute_name = clean_text(payload.get("institution_name"))
    city = clean_text(payload.get("city"))
    debug_enabled = bool(payload.get("debug"))

    validation_result, validation_status = validate_request(institute_name, city, request.remote_addr or "127.0.0.1", use_rate_limit=False)
    if not validation_result.get("valid"):
        return jsonify({"error": validation_result["user_message"], "validation": validation_result}), 400

    job_id = str(uuid.uuid4())
    with JOBS_LOCK:
        JOBS[job_id] = {"lines": [], "done": False, "report_path": None}

    worker = threading.Thread(
        target=run_pipeline_job,
        args=(job_id, validation_result.get("canonical_institute_name") or institute_name, city, debug_enabled),
        daemon=True,
    )
    worker.start()
    return jsonify({"job_id": job_id, "validated_with": validation_status})


@app.get("/stream/<job_id>")
def stream_job(job_id):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if job is None:
            return jsonify({"lines": [], "done": True, "report_path": None}), 404
        return jsonify({"lines": list(job["lines"]), "done": job["done"], "report_path": job["report_path"]})


@app.get("/open_report")
def open_report():
    raw_path = clean_text(request.args.get("path"))
    if not raw_path:
        return jsonify({"ok": False, "error": "Missing path"}), 400
    report_path = Path(raw_path)
    if not report_path.is_absolute():
        report_path = (PROJECT_ROOT / report_path).resolve()
    webbrowser.open(report_path.as_uri())
    return jsonify({"ok": True})


if __name__ == "__main__":
    print("EICH Frontend Server running at http://localhost:5050")
    app.run(host="127.0.0.1", port=5050, debug=False, threaded=True)
