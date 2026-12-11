@echo off
REM ==========================================================
REM  EnterpriseScope - double-click this file to start the app
REM ==========================================================
cd /d "%~dp0"
title EnterpriseScope

REM ---- 1. make sure the Python environment exists and works
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -c "import django, sklearn, shap, reportlab" 1>nul 2>nul && goto database
  .venv\Scripts\python.exe -c "import django, sklearn" 1>nul 2>nul && goto addlibs
  echo The Python environment is broken ^(maybe the folder was moved^). Rebuilding it...
  rmdir /s /q .venv
)
python --version 1>nul 2>nul
if errorlevel 1 (
  echo.
  echo  Python is not installed. Install Python 3.12 or newer from https://www.python.org/downloads/
  echo  ^(tick "Add Python to PATH" during installation^), then double-click START.bat again.
  pause
  exit /b
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)"
if errorlevel 1 (
  echo.
  echo  Your Python version is too old. EnterpriseScope needs Python 3.12 or newer.
  echo  Install it from https://www.python.org/downloads/ ^(tick "Add Python to PATH"^), then run START.bat again.
  pause
  exit /b
)
echo First-time setup: creating the Python environment. This takes a few minutes...
python -m venv .venv
if errorlevel 1 (
  echo  Could not create the Python environment. Check that Python 3.12+ is installed correctly.
  pause
  exit /b
)
.venv\Scripts\python.exe -m pip install --upgrade pip

:addlibs
echo Installing / updating the required Python libraries...
.venv\Scripts\python.exe -m pip install -r requirements.txt

:database
REM ---- 2. create the database + demo users + sample data (first run only)
if not exist db.sqlite3 (
  echo Setting up the database and analysing the sample datasets...
  .venv\Scripts\python.exe manage.py migrate
  .venv\Scripts\python.exe manage.py setup_demo
) else (
  REM apply any database changes from a newer version of the project
  .venv\Scripts\python.exe manage.py migrate --noinput 1>nul
)

REM ---- 3. open the browser and start the web server
echo.
echo  EnterpriseScope is running at  http://127.0.0.1:8000/
echo  Keep this window open while you use the app. Close it to stop.
echo.
start "" http://127.0.0.1:8000/
.venv\Scripts\python.exe manage.py runserver
pause
