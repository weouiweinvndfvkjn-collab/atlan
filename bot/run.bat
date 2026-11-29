@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -m venv .venv
  if errorlevel 1 (
    echo Could not create the venv. Install Python 3.11+ and try again.
    pause
    exit /b 1
  )
)

echo Installing dependencies...
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo.
  echo Created .env — paste your BOT_TOKEN from @BotFather.
  echo Optional: set WEBAPP_URL to your public HTTPS Mini App link.
  echo.
  notepad ".env"
)

echo.
echo Starting Atlanta Market bot...
".venv\Scripts\python.exe" bot.py
echo.
echo Bot stopped.
pause
