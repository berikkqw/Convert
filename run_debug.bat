@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Glass Convert - debug mode (errors are shown here)
".venv\Scripts\python.exe" main.py
echo.
echo Program exited. Copy the text above if there is an error.
pause
