@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul && (python scripts\descargar_datos.py) || (py scripts\descargar_datos.py)
pause
