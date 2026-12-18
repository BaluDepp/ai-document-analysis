@echo off
title StudyLens (dev mode)
REM Use this while editing the frontend: changes show up instantly at http://localhost:5173
if not exist "%~dp0backend\venv\Scripts\activate.bat" (
  echo Run setup.bat first.
  pause & exit /b 1
)
if not exist "%~dp0backend\.env" copy "%~dp0backend\.env.example" "%~dp0backend\.env" >nul
start "StudyLens Backend" cmd /k "cd /d %~dp0backend && call venv\Scripts\activate && python manage.py migrate --noinput && python manage.py runserver 8000"
start "StudyLens Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
timeout /t 5 >nul
start http://localhost:5173
