@echo off
echo ============================================
echo PatchGuard - Quick Start Script
echo ============================================
echo.

REM Check Python version
python --version 2>nul | findstr /C:"3.11" >nul || python --version 2>nul | findstr /C:"3.12" >nul || python --version 2>nul | findstr /C:"3.13" >nul || python --version 2>nul | findstr /C:"3.14" >nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python 3.11 through 3.14 required
    echo Current version:
    python --version
    echo.
    echo Please install Python 3.11-3.13 and try again.
    pause
    exit /b 1
)

echo [OK] Python version check passed
echo.

REM Backend setup
echo ============================================
echo Setting up Backend...
echo ============================================
cd backend

if not exist .venv (
    echo Creating virtual environment...
    python -m venv .venv
    if %ERRORLEVEL% NEQ 0 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat

echo Installing Python dependencies...
pip install -q -r requirements.txt
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to install Python dependencies
    pause
    exit /b 1
)

echo [OK] Backend setup complete
echo.

REM Frontend setup
echo ============================================
echo Setting up Frontend...
echo ============================================
cd ..\frontend

if not exist node_modules (
    echo Installing npm dependencies...
    npm install --legacy-peer-deps
    if %ERRORLEVEL% NEQ 0 (
        echo [ERROR] Failed to install npm dependencies
        pause
        exit /b 1
    )
)

echo [OK] Frontend setup complete
echo.

REM Demo repo setup
echo ============================================
echo Setting up Demo Repository...
echo ============================================
cd ..\demo-repo

if not exist node_modules (
    echo Installing demo repo dependencies...
    npm install
    if %ERRORLEVEL% NEQ 0 (
        echo [WARNING] Demo repo dependencies failed (non-critical)
    ) else (
        echo [OK] Demo repo setup complete
    )
) else (
    echo [OK] Demo repo already configured
)

cd ..

echo.
echo ============================================
echo Setup Complete!
echo ============================================
echo.
echo To start PatchGuard:
echo.
echo 1. Start Backend (in terminal 1):
echo    cd backend
echo    .venv\Scripts\activate
echo    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
echo.
echo 2. Start Frontend (in terminal 2):
echo    cd frontend
echo    npm run dev
echo.
echo 3. Open browser:
echo    http://localhost:5173
echo.
echo See SETUP.md for detailed instructions.
echo See DEMO.md for demo script.
echo.
pause
