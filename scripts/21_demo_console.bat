@echo off
chcp 65001 >nul
cd /d "%~dp0.."
py main.py < scenarios\generate.txt
py main.py < scenarios\crud.txt
py main.py < scenarios\errors.txt
py main.py < scenarios\search_1.txt
py main.py < scenarios\search_2.txt
py main.py < scenarios\search_3.txt
py main.py < scenarios\search_4.txt
py main.py < scenarios\search_5.txt
echo.
echo ===== ALL SCENARIOS FINISHED =====
pause
