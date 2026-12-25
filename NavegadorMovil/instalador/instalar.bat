@echo off
rem Instala Navegador Movil para el usuario actual (no necesita administrador).
setlocal
cd /d "%~dp0"
if not exist "NavegadorMovil\NavegadorMovil.exe" (
  echo No se encuentra la carpeta NavegadorMovil junto a este archivo.
  echo Descomprime el ZIP completo antes de ejecutar este instalador.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0accesos.ps1" -Instalar -Origen "%~dp0NavegadorMovil"
if errorlevel 1 (
  echo.
  echo La instalacion no se pudo completar.
  pause
  exit /b 1
)
echo.
echo Iniciando Navegador Movil...
start "" "%LOCALAPPDATA%\Programs\NavegadorMovil\NavegadorMovil.exe"
exit /b 0
