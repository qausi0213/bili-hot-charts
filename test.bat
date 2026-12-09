@echo off
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [First run] Creating virtual environment and installing dependencies...
    python -m venv venv 2>nul
    if not exist "venv\Scripts\python.exe" (
        py -3 -m venv venv 2>nul
    )
    if not exist "venv\Scripts\python.exe" (
        echo [Error] Python 3.10+ not found. Install it from https://www.python.org/downloads/ and check "Add to PATH".
        pause
        exit /b 1
    )
    venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
)

venv\Scripts\python.exe tests\test_pure.py
pause
