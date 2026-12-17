@echo off
chcp 65001 >nul
cd /d "%~dp0.."
py main_orm.py < scenarios\crud.txt
py main_orm.py < scenarios\errors.txt
echo.
echo ===== ORM SCENARIOS FINISHED =====
pause
