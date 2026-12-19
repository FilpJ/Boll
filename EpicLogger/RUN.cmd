@echo off
cd /d "%~dp0"

if not exist venv\Scripts\python.exe (
    echo Hittar ingen venv. Skapar en...
    py -m venv venv
    venv\Scripts\python.exe -m pip install --upgrade pip >nul
    venv\Scripts\python.exe -m pip install pynput
)

venv\Scripts\python.exe Epic.py


echo.
pause