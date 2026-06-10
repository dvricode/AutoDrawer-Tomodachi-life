@echo off
:: Este script comprueba si se tienen privilegios de administrador.
:: Si no los tiene, se relanza pidiendo los permisos.
net session >nul 2>&1
if %errorLevel% == 0 (
    goto admin
) else (
    echo Solicitando permisos de administrador para ejecutar el bot...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:admin
:: Una vez como administrador, nos movemos a la carpeta del script
cd /d "%~dp0"
echo [OK] Permisos confirmados. Iniciando AutoDrawer...
python main.py
pause
