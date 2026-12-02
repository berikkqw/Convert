@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\installed.flag" (
  echo First run run.bat once ^(it installs the libraries^), then run this file again.
  pause
  exit /b 1
)

set "VPY=.venv\Scripts\python.exe"

rem --- Inno Setup (installer compiler)
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=1"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=1"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=1"
if not defined ISCC (
  echo Installing Inno Setup 6 via winget...
  winget install -e --id JRSoftware.InnoSetup --accept-source-agreements --accept-package-agreements
)

echo Installing PyInstaller...
"%VPY%" -m pip install --upgrade pyinstaller || (pause & exit /b 1)

"%VPY%" build.py || (echo BUILD FAILED & pause & exit /b 1)

echo.
echo Installer is in the Output folder.
explorer "%~dp0Output"
pause
