@echo off
setlocal
set ROOT=%~dp0
set VENV=%ROOT%\.venv
set PYTHON=
if exist "%VENV%\Scripts\python.exe" (
  set PYTHON=%VENV%\Scripts\python.exe
) else (
  python -m venv "%VENV%" || exit /b 1
  set PYTHON=%VENV%\Scripts\python.exe
)
"%PYTHON%" -m pip install --upgrade pip || exit /b 1
if exist "%ROOT%\requirements.txt" (
  "%PYTHON%" -m pip install -r "%ROOT%\requirements.txt" || exit /b 1
)
set PYTHONPATH=%ROOT%
"%PYTHON%" -m pytest -q
exit /b %ERRORLEVEL%
