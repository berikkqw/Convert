@echo off
chcp 65001 >nul
cd /d "%~dp0"

where git >nul 2>nul || (
  echo Installing Git for Windows...
  winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
  echo.
  echo Git installed. CLOSE this window and run push_to_github.bat again.
  pause
  exit /b 0
)

rem --- GitHub Actions workflow (builds the installer on GitHub)
if exist "github-release.yml" (
  if not exist ".github\workflows" mkdir ".github\workflows"
  move /y "github-release.yml" ".github\workflows\release.yml" >nul
)

if not exist ".git" (
  git init -b main
  git remote add origin https://github.com/berikkqw/Convert.git
)
git config user.name >nul 2>nul || git config user.name "berikkqw"
git config user.email >nul 2>nul || git config user.email "berikkqw@users.noreply.github.com"

git add -A
git commit -m "Glass Convert update" || echo (nothing new to commit)

echo.
echo Uploading to GitHub (a browser window may ask you to sign in)...
git push -u origin main || (echo PUSH FAILED & pause & exit /b 1)

for /f "tokens=2 delims==" %%V in ('findstr /b /c:"VERSION = " config.py') do set "VER=%%~V"
set "VER=%VER: =%"
set "VER=%VER:"=%"
git tag -a "v%VER%" -m "v%VER%" 2>nul
git push origin "v%VER%"

echo.
echo DONE. Installer will appear in ~10 minutes at:
echo https://github.com/berikkqw/Convert/releases
start https://github.com/berikkqw/Convert/actions
pause
