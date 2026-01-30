@echo off
REM Windows test runner script

REM Navigate to script directory
cd /d "%~dp0"

REM Run the Python test script
python run_tests.py
exit /b %ERRORLEVEL%
