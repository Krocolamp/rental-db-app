@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo ================================================================
echo   Applying sql\01_extend_schema.sql to rental_db
echo ================================================================
echo.
py tools_apply_sql.py sql\01_extend_schema.sql
echo.
pause
