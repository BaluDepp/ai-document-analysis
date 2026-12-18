@echo off
echo ===== StudyLens first-time setup =====
cd /d "%~dp0backend"
if not exist venv python -m venv venv
if not exist venv\Scripts\activate.bat (echo Could not create the Python environment. Is Python installed? & pause & exit /b 1)
call venv\Scripts\activate
pip install -r requirements.txt
if not exist .env copy .env.example .env
python manage.py migrate
cd /d "%~dp0frontend"
call npm install
call npm run build
echo.
echo Setup finished.
echo 1) Open backend\.env in Notepad and set AI_API_KEY (and AI_MODEL if needed).
echo 2) Then double-click start.bat  ^(it opens http://localhost:8000^)
pause
