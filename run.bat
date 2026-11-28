@echo off
echo ============================================================
echo  Battery Assembly Vision Inspection System
echo  Project ID: PRJ-202611-CSE-001
echo ============================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

REM Check if we're in the right directory
if not exist "backend\main.py" (
    echo Changing to project directory...
    cd /d "%~dp0"
)

REM Install dependencies if needed
echo Checking dependencies...
python -c "import fastapi, ultralytics, cv2" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt --quiet
)

echo.
echo Starting Battery Assembly Vision Inspection System...
echo.
echo  Dashboard:    http://localhost:8000
echo  API Docs:     http://localhost:8000/docs
echo  Health Check: http://localhost:8000/api/health
echo.
echo  NOTE: First run will download YOLOv8n model (~6MB).
echo  Press Ctrl+C to stop the server.
echo.

python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

pause
