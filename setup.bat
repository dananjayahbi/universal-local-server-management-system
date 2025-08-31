@echo off
REM Installation script for Universal Local Server Management System (Windows)

echo Setting up Universal Local Server Management System...

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed. Please install Python 3.8 or higher.
    pause
    exit /b 1
)

REM Show Python version
echo Found Python version:
python --version

REM Install requirements
echo Installing Python dependencies...
pip install -r requirements.txt

if %errorlevel% equ 0 (
    echo Dependencies installed successfully!
    echo.
    echo To run the application, use:
    echo python main.py
    echo.
    echo Setup complete!
    pause
) else (
    echo Error installing dependencies. Please check your Python and pip installation.
    pause
    exit /b 1
)
