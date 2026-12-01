@echo off
REM RPSA website - one-click setup and run (Windows). Double-click, or run from the VS Code terminal.
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Install Python 3.10+ from python.org ^(tick "Add Python to PATH"^) and run this again.
  pause & exit /b 1
)
if not exist venv\Scripts\python.exe (
  echo Creating virtual environment...
  python -m venv venv
)
call venv\Scripts\activate
echo Installing packages...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt || (echo Package install failed & pause & exit /b 1)
python manage.py migrate || (pause & exit /b 1)
echo.
echo ---- Main Approver account (created only the first time) ----
python manage.py create_main_approver --if-missing
echo.
echo Starting server: http://127.0.0.1:8000/   (press Ctrl+C to stop)
start "" http://127.0.0.1:8000/
python manage.py runserver
