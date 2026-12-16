@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto setup_failed
)
".venv\Scripts\python.exe" -c "import vosk, sounddevice, docx, pptx, pypdf, tkinter" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto setup_failed
)
start "" ".venv\Scripts\pythonw.exe" "%~dp0app.py"
exit /b 0

:setup_failed
echo Setup failed. Check that 64-bit Python is installed and your internet connection works.
pause
exit /b 1
