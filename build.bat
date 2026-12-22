@echo off
rem Build the Windows executable. Usage:
rem   build.bat [--onedir] [--console] [--workdir PATH] [--here]
rem Set NOPAUSE=1 to skip the final pause (e.g. when called from another script).
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (set "PY=.venv\Scripts\python.exe") else (set "PY=python")
"%PY%" -m pip install -r requirements.txt -r requirements-build.txt
if errorlevel 1 (
    echo.
    echo BUILD FAILED: could not install the requirements.
    goto :finish
)
"%PY%" build_exe.py %*
if errorlevel 1 (
    echo.
    echo BUILD FAILED - read the messages above.
) else (
    echo.
    echo Build finished successfully.
)
:finish
if not "%NOPAUSE%"=="1" pause
