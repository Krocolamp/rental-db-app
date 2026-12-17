@echo off
chcp 65001 >nul
cd /d "%~dp0.."
py main.py < scenarios\search_4.txt
echo.
pause
