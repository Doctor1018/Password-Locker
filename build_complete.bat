@echo off
REM ============================================
REM  Secure USB Vault - Complete Build Script
REM  Builds executable and installer
REM ============================================

echo.
echo ================================================
echo   SECURE USB VAULT - AUTOMATED BUILD SCRIPT
echo ================================================
echo.

REM Step 1: Install dependencies
echo [Step 1/3] Installing Python dependencies...
echo.
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ERROR: Failed to install dependencies
    echo Please check that Python and pip are installed correctly
    pause
    exit /b 1
)

REM Step 2: Build executable
echo.
echo [Step 2/3] Building standalone executable...
echo.
python build_exe.py
if errorlevel 1 (
    echo.
    echo ERROR: Failed to build executable
    echo Please check build_exe.py for errors
    pause
    exit /b 1
)

REM Step 3: Build installer (if Inno Setup is installed)
echo.
echo [Step 3/3] Compiling Windows installer...
echo.

REM Try common Inno Setup installation paths
set INNO_PATH=""
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set INNO_PATH="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set INNO_PATH="C:\Program Files\Inno Setup 6\ISCC.exe"

if %INNO_PATH%=="" (
    echo.
    echo WARNING: Inno Setup not found!
    echo.
    echo The executable has been built successfully in dist\SecureVault.exe
    echo.
    echo To create the installer:
    echo 1. Download Inno Setup from https://jrsoftware.org/isdl.php
    echo 2. Install Inno Setup
    echo 3. Run this script again OR
    echo 4. Open installer_script.iss in Inno Setup and compile manually
    echo.
    pause
    exit /b 0
)

REM Compile installer
%INNO_PATH% installer_script.iss
if errorlevel 1 (
    echo.
    echo ERROR: Failed to compile installer
    echo Please check installer_script.iss for errors
    pause
    exit /b 1
)

REM Success!
echo.
echo ================================================
echo   BUILD COMPLETED SUCCESSFULLY!
echo ================================================
echo.
echo Output files:
echo.
echo   Standalone Executable:
echo     dist\SecureVault.exe
echo.
echo   Windows Installer:
echo     installer_output\SecureUSBVault_Setup.exe
echo.
echo Next steps:
echo   1. Test the installer on your computer
echo   2. Create a RAR/ZIP package for distribution
echo   3. Share with users!
echo.
echo For distribution packaging instructions, see:
echo   BUILD_INSTALLER_GUIDE.md
echo.

pause
