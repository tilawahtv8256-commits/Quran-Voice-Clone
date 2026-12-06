@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PATH=C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin;%PATH%"
if not exist "logs" mkdir "logs"

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm-ss"') do set "TS=%%i"
set "LOGFILE=logs\autopilot_%TS%.log"

echo ============================================================ > "%LOGFILE%"
echo Tilawah TV - Daily 20 Video Zero-Claim Autopilot (%TS%) >> "%LOGFILE%"
echo ============================================================ >> "%LOGFILE%"

echo [1/2] Checking/Building Daily 20-Slot Queue...
python -u scripts\generate_daily_20_queue.py >> "%LOGFILE%" 2>&1
if errorlevel 1 (
    echo ERROR: Queue generation failed. Check %LOGFILE%
    exit /b 1
)

echo [2/2] Running Autopilot Orchestrator (6 Long API Uploads + 14 Shorts MP4/ZIP)...
python -u scripts\autopilot_orchestrator.py >> "%LOGFILE%" 2>&1
if errorlevel 1 (
    echo WARNING: Some slots reported errors. Check %LOGFILE%
) else (
    echo Daily 20-video autopilot completed cleanly! Log: %LOGFILE%
)
endlocal
