@echo off
cd /d "%~dp0"

rem --- pick a usable Python: stable (final) release, 3.10+ ---
set "PYCMD="
python -c "import sys;sys.exit(0 if sys.version_info[:2]>=(3,10) and sys.version_info.releaselevel=='final' else 1)" >nul 2>nul
if not errorlevel 1 set "PYCMD=python"
if not defined PYCMD py -3 -c "import sys;sys.exit(0 if sys.version_info[:2]>=(3,10) and sys.version_info.releaselevel=='final' else 1)" >nul 2>nul
if not defined PYCMD if not errorlevel 1 set "PYCMD=py -3"
if not defined PYCMD if exist "%APPDATA%\uv\python\cpython-3.14.8-windows-x86_64-none\python.exe" set "PYCMD=%APPDATA%\uv\python\cpython-3.14.8-windows-x86_64-none\python.exe"
if not defined PYCMD goto :nopython

rem --- ensure a working venv exists (skip if present and usable) ---
if not exist "venv\Scripts\python.exe" goto :create
venv\Scripts\python.exe -c "import sys;sys.exit(0 if sys.version_info.releaselevel=='final' else 1)" >nul 2>nul
if errorlevel 1 goto :create
goto :run

:create
echo [First run] Creating virtual environment and installing dependencies...
if exist venv rmdir /s /q venv
%PYCMD% -m venv venv
if not exist "venv\Scripts\python.exe" (
    echo [Error] Failed to create the virtual environment.
    pause
    exit /b 1
)
venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo [Error] Failed to install dependencies. Check your network and try again.
    pause
    exit /b 1
)

:run
venv\Scripts\python.exe tests\test_pure.py
pause
exit /b

:nopython
echo [Error] No usable Python found: need a stable Python 3.10+ release.
echo Install it from https://www.python.org/downloads/ and check "Add to PATH".
pause
exit /b 1
