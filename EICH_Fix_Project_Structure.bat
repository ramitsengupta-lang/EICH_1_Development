@echo off
REM =========================================================
REM EICH SYSTEM — STRUCTURE FIX SCRIPT
REM Purpose:
REM Apply minor bug-level improvements under design freeze.
REM This script only fixes structure issues and does NOT
REM change architecture.
REM =========================================================

echo.
echo ================================================
echo Applying EICH Folder Structure Fixes
echo ================================================
echo.

REM ------------------------------------------------
REM Ensure Reports Folder Exists
REM ------------------------------------------------
REM Reports folder stores generated HTML reports
if not exist reports mkdir reports

REM Ensure generated_reports subfolder exists
if not exist reports\generated_reports mkdir reports\generated_reports

echo Reports folder verified.

REM ------------------------------------------------
REM Ensure Cache Folder Structure
REM ------------------------------------------------
REM Cache is used to store AI extracted institution data
if not exist data mkdir data
if not exist data\cache mkdir data\cache
if not exist data\cache\institutions mkdir data\cache\institutions

echo Cache structure verified.

REM ------------------------------------------------
REM Ensure Schema Folder Exists
REM ------------------------------------------------
REM JSON schemas used for validation
if not exist data\schemas mkdir data\schemas

echo Schema folder verified.

REM ------------------------------------------------
REM Ensure Logs Folder Exists
REM ------------------------------------------------
REM Logs capture system runtime logs
if not exist logs mkdir logs

echo Logs folder verified.

REM ------------------------------------------------
REM Create Python Package Initialization Files
REM ------------------------------------------------
REM These allow proper Python module imports

if not exist src\api_*init*_.py type nul > src\api_*init*_.py
if not exist src\ai_engine_*init*_.py type nul > src\ai_engine_*init*_.py
if not exist src\scoring_engine_*init*_.py type nul > src\scoring_engine_*init*_.py
if not exist src\reporting_engine_*init*_.py type nul > src\reporting_engine_*init*_.py
if not exist src\validation_*init*_.py type nul > src\validation_*init*_.py
if not exist src\utils_*init*_.py type nul > src\utils_*init*_.py
if not exist src\main_*init*_.py type nul > src\main_*init*_.py

echo Python package initialization files verified.

REM ------------------------------------------------
REM Final Status
REM ------------------------------------------------
echo.
echo ================================================
echo EICH Structure Fix Completed Successfully
echo ================================================
echo.
pause
