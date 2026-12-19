@echo off
setlocal
cd /d "%~dp0\..\.."
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0descargar_imagenes.py"
) else (
  where python >nul 2>nul
  if %errorlevel%==0 (
    python "%~dp0descargar_imagenes.py"
  ) else (
    echo No se encontro Python 3. Instala Python desde https://www.python.org/downloads/ y vuelve a ejecutar este archivo.
    pause
    exit /b 1
  )
)
endlocal
