@echo off
chcp 65001 >nul
cd /d "%~dp0"

rem --- Prefer a stable Python (3.12 / 3.13 / 3.11): all libraries have ready wheels there
set "PY="
for %%V in (3.12 3.13 3.11) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V"
  )
)
if not defined PY (
  where py >nul 2>nul && set "PY=py -3"
)
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Python not found. Install Python 3.12 from https://www.python.org/downloads/
  echo IMPORTANT: tick "Add python.exe to PATH" during install.
  pause
  exit /b 1
)

rem --- Previous failed install: recreate environment
if exist ".venv\Scripts\python.exe" if not exist ".venv\installed.flag" (
  echo Removing incomplete environment...
  rmdir /s /q ".venv"
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Creating virtual environment with: %PY%
  %PY% -m venv .venv || (pause & exit /b 1)
)

set "VPY=.venv\Scripts\python.exe"

if not exist ".venv\installed.flag" (
  "%VPY%" -c "import sys; print('Python', sys.version)"
  echo [2/3] Installing core libraries...
  "%VPY%" -m pip install --upgrade pip
  "%VPY%" -m pip install -r requirements.txt || (echo Core install failed & pause & exit /b 1)

  echo [3/3] Installing optional libraries ^(each separately^)...
  for %%P in (python-docx pdf2docx onnxruntime rembg) do (
    echo   - %%P
    "%VPY%" -m pip install %%P >nul 2>nul && (echo     OK) || (echo     SKIPPED - not available for this Python)
  )
  echo ok> ".venv\installed.flag"
)

start "" ".venv\Scripts\pythonw.exe" "%~dp0main.py" %*
