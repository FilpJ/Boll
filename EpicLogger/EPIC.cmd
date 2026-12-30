@echo off
cd /d "%~dp0"

REM ANSI-style colors via PowerShell (cmd.exe has no portable ANSI support).
powershell -NoProfile -Command "Write-Host '=== Keyboard Tester: preparing environment ===' -ForegroundColor Cyan"

REM 1. Check if Python exists
where python >nul 2>nul
if %errorlevel% neq 0 (
    where py >nul 2>nul
    if %errorlevel% neq 0 (
        powershell -NoProfile -Command "Write-Host 'Python was not found on this computer.' -ForegroundColor Red"
        echo.
        powershell -NoProfile -Command "Write-Host 'Opening Python''s download page. Install Python,' -ForegroundColor Red"
        powershell -NoProfile -Command "Write-Host 'make sure to check Add Python to PATH in the installer,' -ForegroundColor Red"
        powershell -NoProfile -Command "Write-Host 'and then run this file again.' -ForegroundColor Red"
        start https://www.python.org/downloads/
        pause
        exit /b 1
    )
    set PYCMD=py
) else (
    set PYCMD=python
)

REM 2. Create venv if it doesn't exist
if not exist venv\Scripts\python.exe (
    echo Creating virtual environment...
    %PYCMD% -m venv venv
    if errorlevel 1 (
        powershell -NoProfile -Command "Write-Host 'Failed to create virtual environment.' -ForegroundColor Red"
        pause
        exit /b 1
    )
)

REM 3. Install dependencies
powershell -NoProfile -Command "Write-Host 'Installing dependencies...' -ForegroundColor DarkYellow"
venv\Scripts\python.exe -m pip install --upgrade pip --quiet
if errorlevel 1 (
    powershell -NoProfile -Command "Write-Host 'Failed to upgrade pip.' -ForegroundColor Red"
    pause
    exit /b 1
)
venv\Scripts\python.exe -m pip install pynput --quiet
if errorlevel 1 (
    powershell -NoProfile -Command "Write-Host 'Failed to install pynput.' -ForegroundColor Red"
    pause
    exit /b 1
)

REM 4. Run the script
powershell -NoProfile -Command "Write-Host '=== Starting keyboard tester ===' -ForegroundColor Yellow"
venv\Scripts\python.exe Epic.py %*
set "EXIT_CODE=%errorlevel%"

echo.
pause
exit /b %EXIT_CODE%
