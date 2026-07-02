@echo off
REM Build script for Poker GTO Trainer Windows executable

echo ====================================
echo Poker GTO Trainer - Build Script
echo ====================================
echo.

REM Check if PyInstaller is installed
python -c "import PyInstaller" 2>nul
if %errorlevel% neq 0 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
    if %errorlevel% neq 0 (
        echo Failed to install PyInstaller. Please install manually:
        echo pip install pyinstaller
        pause
        exit /b 1
    )
)

echo.
echo Building executable...
echo.

REM Clean previous build
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

REM Build with PyInstaller
pyinstaller poker_trainer.spec --clean

if %errorlevel% neq 0 (
    echo.
    echo ====================================
    echo BUILD FAILED
    echo ====================================
    pause
    exit /b 1
)

echo.
echo ====================================
echo BUILD SUCCESSFUL
echo ====================================
echo.
echo Executable location: dist\PokerGTOTrainer.exe
echo.
echo To test the build:
echo   - Navigate to the dist folder
echo   - Run PokerGTOTrainer.exe
echo.

pause