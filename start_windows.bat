@echo off
setlocal
cd /d %~dp0
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found. Install Python 3.10 or newer.
    pause
    exit /b 1
)
if not exist venv python -m venv venv
call venv\Scripts\activate.bat
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    pause
    exit /b 1
)
cd backend
start "" cmd /c "timeout /t 3 >nul && start http://localhost:8000"
python -m uvicorn main:app --host 0.0.0.0 --port 8000
pause
