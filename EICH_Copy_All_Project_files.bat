@echo off
SETLOCAL ENABLEDELAYEDEXPANSION

echo ====================================
echo EICH FULL PROJECT COPY (DEBUG MODE)
echo ====================================

REM ------------------------------------
REM SET PATHS
REM ------------------------------------

set SOURCE_DIR=%cd%
set DEST_DIR=%SOURCE_DIR%\Testing_Files

REM ------------------------------------
REM RESET DESTINATION
REM ------------------------------------

if exist "%DEST_DIR%" (
    echo Removing old Testing_Files...
    rmdir /s /q "%DEST_DIR%"
)

mkdir "%DEST_DIR%"

REM ------------------------------------
REM ROBOCOPY (FULL COPY WITH EXCLUSIONS)
REM ------------------------------------

echo Copying project (excluding sensitive & junk files)...

robocopy "%SOURCE_DIR%" "%DEST_DIR%" /E ^
 /XD "%SOURCE_DIR%\Testing_Files" ^
     "%SOURCE_DIR%\venv" ^
     "%SOURCE_DIR%\.venv" ^
     "%SOURCE_DIR%\__pycache__" ^
     "%SOURCE_DIR%\.git" ^
     "%SOURCE_DIR%\node_modules" ^
 ^
 /XF *.pyc *.log *.tmp *.cache ^
     "Gemini API Key.txt" ^
 ^
 /R:2 /W:2 /NFL /NDL

REM ------------------------------------
REM DONE
REM ------------------------------------

echo.
echo ====================================
echo COPY COMPLETED (Gemini Key EXCLUDED)
echo Folder ready: Testing_Files
echo ====================================

pause