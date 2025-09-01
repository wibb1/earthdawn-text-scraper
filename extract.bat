@echo off
REM Earthdawn PDF Text Extractor Setup and Runner
REM This batch file sets up the Python environment and runs the extraction

echo ========================================
echo  Earthdawn PDF Text Extractor
echo ========================================
echo.

REM Check if Python is available
py --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

echo Python is available
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating Python virtual environment...
    py -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo Virtual environment created successfully
    echo.
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install requirements
echo Installing PDF processing libraries...
pip install -r requirements.txt

if errorlevel 1 (
    echo ERROR: Failed to install requirements
    echo You may need to run this as administrator or check your internet connection
    pause
    exit /b 1
)

echo.
echo Installation complete!
echo.

REM Run the extraction
echo Starting PDF text extraction...
echo.
py practical_multi_extractor.py

echo.
echo Extraction complete! Check the text-books folder for results.
echo Log file: pdf_extraction.log
echo.
