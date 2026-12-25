@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo No se encontro el entorno virtual .venv. Creandolo...
    py -3 -m venv .venv 2>nul || python -m venv .venv
    if errorlevel 1 goto :error
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto :error
)

start "" ".venv\Scripts\pythonw.exe" "%~dp0main.py"
exit /b 0

:error
echo No se pudo preparar el entorno de Python.
echo Instala Python 3.10 o superior y vuelve a intentarlo.
pause
exit /b 1
