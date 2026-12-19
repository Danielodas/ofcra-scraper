@echo off
setlocal
cd /d "%~dp0"
title OFCRA Scraper

set "VENV_PY=venv\Scripts\python.exe"

rem ----------------------------------------------------------------------
rem  First run only: find Python 3.10+ and create the virtual environment
rem ----------------------------------------------------------------------
if exist "%VENV_PY%" goto check_venv

echo [Step 1/3] Looking for Python 3.10 or higher...
set "PY="
for %%V in (3 3.13 3.12 3.11 3.10) do (
    if not defined PY (
        py -%%V -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
        if not errorlevel 1 set "PY=py -%%V"
    )
)
if not defined PY (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if not errorlevel 1 set "PY=python"
)
if not defined PY goto no_python

echo Found: %PY%
echo Creating the virtual environment in the "venv" folder...
%PY% -m venv venv
if errorlevel 1 goto venv_failed

:check_venv
"%VENV_PY%" -c "import sys" >nul 2>&1
if errorlevel 1 goto venv_broken

rem ----------------------------------------------------------------------
rem  Install libraries and the browser: first run, or when requirements.txt
rem  has changed since the last successful install
rem ----------------------------------------------------------------------
fc /b requirements.txt "venv\requirements.installed" >nul 2>&1
if not errorlevel 1 goto run

echo [Step 2/3] Installing libraries (this can take a minute)...
"%VENV_PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto install_failed

echo [Step 3/3] Downloading the browser used for scraping (Chromium, about 150 MB)...
"%VENV_PY%" -m playwright install chromium
if errorlevel 1 goto install_failed

copy /y requirements.txt "venv\requirements.installed" >nul

rem ----------------------------------------------------------------------
rem  Run the program
rem ----------------------------------------------------------------------
:run
"%VENV_PY%" main.py
set "EXITCODE=%errorlevel%"
if not "%EXITCODE%"=="0" pause
exit /b %EXITCODE%

rem ----------------------------------------------------------------------
rem  Error messages
rem ----------------------------------------------------------------------
:no_python
echo.
echo Python 3.10 or higher was not found on this computer.
echo.
echo   1. Install it from https://www.python.org/downloads/
echo      (keep the default options, and tick "Add python.exe to PATH" if you see it)
echo   2. Run this file again.
echo.
start "" "https://www.python.org/downloads/"
pause
exit /b 1

:venv_failed
echo.
echo Could not create the virtual environment.
echo Delete the "venv" folder if it exists and run this file again.
pause
exit /b 1

:venv_broken
echo.
echo The "venv" folder does not work on this computer (it may have been copied from another one).
echo Delete the "venv" folder and run this file again.
pause
exit /b 1

:install_failed
echo.
echo The installation failed. Check your internet connection and run this file again.
pause
exit /b 1
