@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3 was not found. Install Python 3.9 or newer and try again.
        pause
        exit /b 1
    )
    set "PYTHON=python"
) else (
    set "PYTHON=py -3"
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating the presentation environment...
    %PYTHON% -m venv .venv
    if errorlevel 1 (
        echo Could not create the Python environment.
        pause
        exit /b 1
    )
)

if not exist ".venv\.requirements-installed" (
    echo Installing app requirements. This may take a few minutes...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Could not install app requirements. Check your internet connection and try again.
        pause
        exit /b 1
    )
    echo ready> ".venv\.requirements-installed"
)

echo Starting Resume Keyword Extractor. Close this window to stop the app.
".venv\Scripts\python.exe" -m streamlit run streamlit_app.py --server.headless false --browser.gatherUsageStats false
if errorlevel 1 (
    echo The app stopped with an error.
    pause
)
