@echo off
chcp 65001 >nul
cd /d "%~dp0.."
py main.py < scenarios\crud.txt
echo.
pause
