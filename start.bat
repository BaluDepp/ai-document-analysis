@echo off
title StudyLens
cd /d "%~dp0backend"

if not exist venv\Scripts\activate.bat (
  echo Setup has not been done yet. Running setup.bat first...
  call "%~dp0setup.bat"
  exit /b
)
if not exist .env copy .env.example .env >nul

findstr /b /c:"AI_API_KEY=" .env | findstr /v /c:"AI_API_KEY=$" >nul
if errorlevel 1 (
  echo.
  echo  NOTE: AI_API_KEY is empty in backend\.env
  echo  Login and uploads will work, but analysis and chat need a key.
  echo  Free key: https://console.groq.com/keys  ^(set AI_PROVIDER=groq^)
  echo.
)

if not exist "%~dp0frontend\dist\index.html" (
  echo Building the website first...
  cd /d "%~dp0frontend"
  call npm install
  call npm run build
  cd /d "%~dp0backend"
)

call venv\Scripts\activate
python manage.py migrate --noinput
echo.
echo  StudyLens is starting at http://localhost:8000
echo  Keep this window open. Press Ctrl+C to stop.
echo.
start "" /b cmd /c "timeout /t 3 >nul & start http://localhost:8000"
python manage.py runserver 8000
pause
