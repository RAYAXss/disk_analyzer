@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [setup] venv introuvable, creation...
    python -m venv venv || goto :error
    venv\Scripts\python.exe -m pip install -r requirements.txt || goto :error
)

venv\Scripts\python.exe main.py
exit /b 0

:error
echo.
echo Echec de l'installation. Verifiez que Python est installe et dans le PATH.
pause
exit /b 1
