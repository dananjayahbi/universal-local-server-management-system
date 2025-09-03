@echo off
REM Build script for Web Application Manager Portable Executable
REM This script creates a standalone .exe file that can be run without Python installation

echo 🚀 Building Web Application Manager Portable Executable...
echo 📍 Current directory: %CD%

REM Check if icon files exist
if not exist "icon.ico" (
    echo ❌ Error: icon.ico not found!
    pause
    exit /b 1
)

if not exist "icon.png" (
    echo ❌ Error: icon.png not found!
    pause
    exit /b 1
)

REM Check if PyInstaller is installed
pyinstaller --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 📦 PyInstaller not found, installing...
    pip install pyinstaller
)

REM Clean previous builds
echo 🧹 Cleaning previous build files...
if exist "build\" rmdir /s /q "build"
if exist "dist\" rmdir /s /q "dist"
if exist "*.spec" del "*.spec"

REM Build the executable
echo 🔨 Building executable with custom icon...
pyinstaller --onefile --windowed --name "WebAppManager" --icon="icon.ico" --add-data "icon.ico;." --add-data "icon.png;." main.py

REM Check if build was successful
if exist "dist\WebAppManager.exe" (
    echo ✅ Build successful!
    echo 📁 Executable location: dist\WebAppManager.exe
    for %%I in ("dist\WebAppManager.exe") do echo 📊 File size: %%~zI bytes
    echo.
    echo 🎉 Web Application Manager Portable Executable is ready!
    echo 👉 You can now copy 'dist\WebAppManager.exe' to any Windows computer
    echo    and run it without installing Python or any dependencies.
) else (
    echo ❌ Build failed!
    pause
    exit /b 1
)

pause
