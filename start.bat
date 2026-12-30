@echo off
setlocal
title CareerMatch AI Launcher

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

if not exist "%ROOT%\.env" (
    if exist "%ROOT%\.env.example" (
        copy /Y "%ROOT%\.env.example" "%ROOT%\.env" >nul
        echo Created .env from .env.example
    )
)

if not exist "%ROOT%\frontend\node_modules" (
    echo Installing frontend dependencies...
    pushd "%ROOT%\frontend"
    call npm install
    if errorlevel 1 (
        popd
        echo Frontend npm install failed.
        pause
        exit /b 1
    )
    popd
)

echo Starting CareerMatch AI Backend (http://localhost:8000) ...
if exist "%ROOT%\backend\.venv\Scripts\activate.bat" (
    start "CareerMatch AI - Backend" /D "%ROOT%\backend" cmd /k "call .venv\Scripts\activate.bat && alembic upgrade head && uvicorn app.main:app --reload --port 8000"
) else (
    start "CareerMatch AI - Backend" /D "%ROOT%\backend" cmd /k "alembic upgrade head && uvicorn app.main:app --reload --port 8000"
)

echo Starting CareerMatch AI Frontend (http://localhost:3000) ...
start "CareerMatch AI - Frontend" /D "%ROOT%\frontend" cmd /k "npm run dev"

echo.
echo ==================================================
echo   CareerMatch AI is starting!
echo   Frontend : http://localhost:3000
echo   Backend  : http://localhost:8000
echo   API Docs : http://localhost:8000/docs
echo ==================================================
echo Close the two server windows to stop the app.
echo.
timeout /t 5 /nobreak >nul
start "" "http://localhost:3000"
