@echo off
cd /d "%~dp0"

echo === Keyboard Tester: preparing environment ===

REM 1. Check if Python exists
where python >nul 2>nul
if %errorlevel% neq 0 (
    where py >nul 2>nul
    if %errorlevel% neq 0 (
        echo Python was not found on this computer.
        echo.
        echo Opening Python's download page. Install Python,
        echo make sure to check "Add Python to PATH" in the installer,
        echo and then run this file again.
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
)

REM 3. Install dependencies
echo Installing dependencies...
venv\Scripts\python.exe -m pip install --upgrade pip --quiet
venv\Scripts\python.exe -m pip install pynput --quiet

REM 4. Run the script
echo === Starting keyboard tester ===
venv\Scripts\python.exe Epic.py %*

echo.
pause