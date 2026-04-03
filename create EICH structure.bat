@echo off

REM ============================================================
REM EICH PROJECT SETUP SCRIPT
REM ------------------------------------------------------------
REM This script prepares the development environment.
REM It performs the following steps:
REM 1. Verify Python installation
REM 2. Verify pip availability
REM 3. Create Python virtual environment
REM 4. Install required libraries
REM 5. Verify project folder structure
REM ============================================================

echo.
echo ==================================================
echo EICH PROJECT SETUP INITIALIZING
echo ==================================================
echo.

REM ==================================================
REM STEP 1 - CHECK PYTHON
REM ==================================================

echo Checking Python installation...

python --version >nul 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo Python is not installed.
    echo Please install Python from https://www.python.org
    pause
    exit
)

echo Python detected.
echo.

REM ==================================================
REM STEP 2 - CHECK PIP
REM ==================================================

echo Checking pip availability...

python -m pip --version >nul 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo pip not found. Installing pip...
    python -m ensurepip --upgrade
)

echo pip ready.
echo.

REM ==================================================
REM STEP 3 - CREATE VIRTUAL ENVIRONMENT
REM ==================================================

echo Checking virtual environment...

IF NOT EXIST venv (
    echo Creating virtual environment...
    python -m venv venv
) ELSE (
    echo Virtual environment already exists.
)

echo.

REM ==================================================
REM STEP 4 - ACTIVATE VIRTUAL ENVIRONMENT
REM ==================================================

echo Activating virtual environment...

call venv\Scripts\activate

echo.

REM ==================================================
REM STEP 5 - INSTALL REQUIRED LIBRARIES
REM ==================================================

echo Installing required libraries...

IF EXIST requirements.txt (
    python -m pip install -r requirements.txt
) ELSE (
    echo requirements.txt not found.
)

echo Libraries ready.
echo.

REM ==================================================
REM STEP 6 - VERIFY PROJECT FOLDERS
REM ==================================================

echo Verifying project folders...

REM DATA

if not exist data mkdir data
if not exist data\raw_inputs mkdir data\raw_inputs
if not exist data\benchmark_cases mkdir data\benchmark_cases
if not exist data\test_cases mkdir data\test_cases
if not exist data\schemas mkdir data\schemas

REM REPORTS

if not exist reports mkdir reports
if not exist reports\generated_reports mkdir reports\generated_reports

REM LOGS

if not exist logs mkdir logs
if not exist logs\scoring_traces mkdir logs\scoring_traces
if not exist logs\ai_traces mkdir logs\ai_traces
if not exist logs\system_logs mkdir logs\system_logs

REM TEMPLATES

if not exist templates mkdir templates

REM STATIC

if not exist static mkdir static
if not exist static\css mkdir static\css
if not exist static\js mkdir static\js
if not exist static\images mkdir static\images

REM MODULES

if not exist ai_modules mkdir ai_modules

REM CONFIG

if not exist config mkdir config

REM UTILS

if not exist utils mkdir utils

echo.
echo ==================================================
echo EICH DEVELOPMENT ENVIRONMENT READY
echo ==================================================
echo.

pause