@echo off
cd /d "d:\Market Scopping and Research\EICH 1 Development\EICH_1_Development"
if exist ".venv\Scripts\activate.bat" (
  call ".venv\Scripts\activate.bat"
) else if exist "venv\Scripts\activate.bat" (
  call "venv\Scripts\activate.bat"
)
start /B python eich_frontend_server.py
timeout /t 2 /nobreak >nul
start http://localhost:5050
