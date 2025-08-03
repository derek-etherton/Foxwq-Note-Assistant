@echo off
echo Setting up Go Notes Helper...
echo.

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH.
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

:: Install required packages
echo Installing required Python packages...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo Failed to install packages. Trying with --user flag...
    pip install --user -r requirements.txt
)

echo.
echo Setup complete! You can now run the Go Notes Helper with:
echo python go_notes_helper.py
echo.
pause
