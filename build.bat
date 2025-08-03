@echo off
REM Build script for Go Notes Helper
REM This batch file runs the Python build script

echo Building Go Notes Helper...
python build.py

echo.
echo Press any key to exit...
pause >nul
