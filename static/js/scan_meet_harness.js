const config = window.scanMeetConfig || { institutes: [] };

const institutionSelect = document.getElementById("institutionSelect");
const cityInput = document.getElementById("cityInput");
const debugCheckbox = document.getElementById("debugCheckbox");
const scanButton = document.getElementById("scanButton");
const clearScreenButton = document.getElementById("clearScreenButton");
const openLastReportButton = document.getElementById("openLastReportButton");
const rerunLastScanButton = document.getElementById("rerunLastScanButton");
const updaterScreen = document.getElementById("updaterScreen");
const runStatus = document.getElementById("runStatus");
const reportPath = document.getElementById("reportPath");

let eventSource = null;

function syncCityFromInstitute() {
    const selectedOption = institutionSelect.options[institutionSelect.selectedIndex];
    const mappedCity = selectedOption?.dataset.city || "";
    cityInput.value = mappedCity;
}

function appendLogLine(message, level = "output") {
    if (!message) {
        return;
    }

    const line = document.createElement("span");
    line.className = `log-line log-${level}`;
    line.textContent = message;
    updaterScreen.appendChild(line);
    updaterScreen.scrollTop = updaterScreen.scrollHeight;
}

function setStatus(status) {
    runStatus.textContent = status;
    runStatus.className = "status-badge";
    runStatus.classList.add(`status-${status.toLowerCase()}`);

    const isRunning = status === "Running";
    scanButton.disabled = isRunning;
    scanButton.textContent = isRunning ? "Scanning..." : "Scan";
}

function setReportPath(value) {
    reportPath.textContent = value
        ? `Last report: ${value}`
        : "Last report: Not available yet";
}

async function refreshStatus() {
    const response = await fetch("/api/status");
    const payload = await response.json();

    setStatus(payload.status || "Idle");
    setReportPath(payload.last_report_path);

    if (payload.last_request) {
        const { institution, city, debug } = payload.last_request;
        const option = [...institutionSelect.options].find(
            item => item.value === institution && item.dataset.city === city,
        );
        if (option) {
            institutionSelect.value = institution;
            option.selected = true;
        }
        if (city) {
            cityInput.value = city;
        }
        debugCheckbox.checked = Boolean(debug);
    }
}

async function postJson(url, payload) {
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: payload ? JSON.stringify(payload) : null,
    });

    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.message || "Request failed");
    }
    return data;
}

function connectLogStream() {
    if (eventSource) {
        eventSource.close();
    }

    eventSource = new EventSource("/api/log-stream");
    eventSource.onmessage = event => {
        const payload = JSON.parse(event.data);
        if (payload.level !== "heartbeat") {
            appendLogLine(payload.message, payload.level);
        }

        if (payload.status) {
            setStatus(payload.status);
        }

        if (payload.report_path) {
            setReportPath(payload.report_path);
        }
    };
}

institutionSelect.addEventListener("change", syncCityFromInstitute);

scanButton.addEventListener("click", async () => {
    updaterScreen.textContent = "";
    setStatus("Running");
    setReportPath(null);

    try {
        await postJson("/api/start-scan", {
            institution: institutionSelect.value,
            city: cityInput.value,
            debug: debugCheckbox.checked,
        });
        appendLogLine("[SYSTEM] Scan request accepted", "info");
    } catch (error) {
        appendLogLine(`[SYSTEM] ${error.message}`, "error");
        await refreshStatus();
    }
});

clearScreenButton.addEventListener("click", () => {
    updaterScreen.textContent = "";
});

openLastReportButton.addEventListener("click", async () => {
    try {
        const payload = await postJson("/api/open-last-report");
        setReportPath(payload.report_path);
        appendLogLine("[SYSTEM] Opened last report", "info");
    } catch (error) {
        appendLogLine(`[SYSTEM] ${error.message}`, "error");
    }
});

rerunLastScanButton.addEventListener("click", async () => {
    updaterScreen.textContent = "";
    setStatus("Running");

    try {
        await postJson("/api/rerun-last");
        appendLogLine("[SYSTEM] Previous scan requeued", "info");
    } catch (error) {
        appendLogLine(`[SYSTEM] ${error.message}`, "error");
        await refreshStatus();
    }
});

syncCityFromInstitute();
connectLogStream();
refreshStatus().catch(error => {
    appendLogLine(`[SYSTEM] Failed to load initial status: ${error.message}`, "error");
});
