@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo Removing trigger before bulk load (row-level trigger slows mass insert)...
py tools_apply_sql.py lab2\sql\21_drop_trigger.sql
py main.py < scenarios\generate_lab2.txt
echo.
pause
