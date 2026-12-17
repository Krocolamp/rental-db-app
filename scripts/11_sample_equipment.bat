@echo off
chcp 65001 >nul
cd /d "%~dp0.."
py main.py < scenarios\sample_equipment.txt
echo.
pause
