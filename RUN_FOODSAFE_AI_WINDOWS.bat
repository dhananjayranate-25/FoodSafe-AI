@echo off
setlocal EnableExtensions DisableDelayedExpansion

REM ============================================================
REM FoodSafe AI - Windows Launcher
REM ============================================================
REM
REM Project location:
REM   H:\My Drive\7th Sem\edai\ML Processing & Model Training\FoodSafeAI_Project
REM
REM Python environment:
REM   C:\FoodSafeAI_Venv
REM
REM IMPORTANT:
REM The project is on Google Drive (H:), but Python packages are
REM intentionally kept on the local C: drive.
REM
REM This avoids package installation/uninstallation problems caused
REM by the Google Drive virtual filesystem.
REM ============================================================


REM ============================================================
REM 1. PROJECT CONFIGURATION
REM ============================================================

set "PROJECT_DIR=%~dp0"
set "PYTHON_EXE=C:\FoodSafeAI_Venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" set "PYTHON_EXE=%PROJECT_DIR%.venv\Scripts\python.exe"

set "REQ_FILE=%PROJECT_DIR%requirements.txt"
set "MAIN_FILE=%PROJECT_DIR%backend\app\main.py"
set "VERIFY_FILE=%PROJECT_DIR%scripts\verify_system.py"


REM ============================================================
REM 2. MOVE TO PROJECT DIRECTORY
REM ============================================================

cd /d "%PROJECT_DIR%"

if errorlevel 1 (
    echo.
    echo ==========================================
    echo ERROR: Could not access project directory.
    echo ==========================================
    echo.
    echo Project:
    echo "%PROJECT_DIR%"
    echo.
    pause
    exit /b 1
)


REM ============================================================
REM 3. CHECK REQUIRED PROJECT FILES
REM ============================================================

if not exist "%REQ_FILE%" goto :missing_files
if not exist "%MAIN_FILE%" goto :missing_files
if not exist "%VERIFY_FILE%" goto :missing_files


REM ============================================================
REM 4. CHECK LOCAL PYTHON ENVIRONMENT
REM ============================================================

if not exist "%PYTHON_EXE%" goto :python_missing


REM ============================================================
REM 5. HEADER
REM ============================================================

echo.
echo ==========================================
echo        FoodSafe AI - Starting
echo ==========================================
echo.

echo Project:
echo "%PROJECT_DIR%"
echo.

echo Python:
echo "%PYTHON_EXE%"
echo.


REM ============================================================
REM 6. CHECK PYTHON
REM ============================================================

"%PYTHON_EXE%" --version

if errorlevel 1 goto :python_failed

echo.


REM ============================================================
REM 7. VERIFY FOODSAFE AI
REM ============================================================

echo ==========================================
echo    Verifying FoodSafe AI installation
echo ==========================================
echo.

"%PYTHON_EXE%" "%VERIFY_FILE%"

if errorlevel 1 goto :verification_failed


echo.
echo ==========================================
echo       VERIFICATION PASSED
echo ==========================================
echo.


REM ============================================================
REM 8. CHECK WHETHER PORT 8000 IS ALREADY IN USE
REM ============================================================

echo Checking port 8000...

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
"$c = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; if ($c) { exit 1 } else { exit 0 }"

if not errorlevel 1 goto :port_available

echo.
echo ==========================================
echo ERROR: Port 8000 is already in use.
echo ==========================================
echo.
echo FoodSafe AI may already be running.
echo.
echo Open:
echo http://127.0.0.1:8000
echo.
echo If it is not FoodSafe AI, close the process
echo using port 8000 and run this launcher again.
echo.
start "" "http://127.0.0.1:8000"
pause
exit /b 1


:port_available


REM ============================================================
REM 9. START FASTAPI BACKEND
REM ============================================================

echo.
echo ==========================================
echo       Starting FoodSafe AI backend
echo ==========================================
echo.

REM
REM IMPORTANT:
REM Do NOT use:
REM
REM   cmd.exe /k "cd ... && python ..."
REM
REM
REM because the project path contains:
REM
REM   ML Processing & Model Training
REM
REM The START /D method below avoids that nested-command quoting
REM problem completely.
REM

start "FoodSafe AI Backend" /D "%PROJECT_DIR%" "%PYTHON_EXE%" ^
-m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

if errorlevel 1 goto :backend_start_failed


REM ============================================================
REM 10. WAIT FOR BACKEND TO BECOME READY
REM ============================================================

echo Waiting for backend...

set /a WAIT_COUNT=0

:wait_for_backend

timeout /t 1 /nobreak >nul

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
"try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 500) { exit 0 } else { exit 1 } } catch { exit 1 }"

if not errorlevel 1 goto :backend_ready

set /a WAIT_COUNT+=1

if %WAIT_COUNT% GEQ 20 goto :backend_timeout

goto :wait_for_backend


REM ============================================================
REM 11. BACKEND READY
REM ============================================================

:backend_ready

echo.
echo ==========================================
echo       FOODSAFE AI IS READY
echo ==========================================
echo.
echo Application:
echo http://127.0.0.1:8000
echo.
echo Backend:
echo Running
echo.
echo Python:
echo C:\FoodSafeAI_Venv
echo.
echo Keep the backend window open while using
echo the application.
echo.

start "" "http://127.0.0.1:8000"

echo.
echo Browser opened.
echo.
echo This launcher window can now be closed.
echo The backend Command Prompt must remain open.
echo.

endlocal
exit /b 0


REM ============================================================
REM ERROR HANDLERS
REM ============================================================


:missing_files

echo