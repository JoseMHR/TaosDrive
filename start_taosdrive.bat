@echo off
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
    python app.py
    goto :end
)
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 app.py
    goto :end
)
echo [ERROR] No se encontro Python 3 en el sistema.
echo Descargalo desde https://www.python.org/downloads/ y marca "Add Python to PATH".
pause
:end
