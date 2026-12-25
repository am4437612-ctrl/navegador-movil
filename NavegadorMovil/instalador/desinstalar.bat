@echo off
rem Desinstala Navegador Movil del usuario actual (conserva o borra los datos segun lo elijas).
setlocal
set "DESTINO=%LOCALAPPDATA%\Programs\NavegadorMovil"
if not exist "%DESTINO%\accesos.ps1" (
  echo Navegador Movil no esta instalado para este usuario.
  pause
  exit /b 1
)
set "TMPPS=%TEMP%\navegador_movil_desinstalar.ps1"
copy /y "%DESTINO%\accesos.ps1" "%TMPPS%" >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%TMPPS%" -Desinstalar
set "RC=%ERRORLEVEL%"
del "%TMPPS%" >nul 2>&1
if not "%RC%"=="0" (
  echo.
  echo La desinstalacion no se pudo completar.
  pause
  exit /b %RC%
)
echo.
pause
exit /b 0
