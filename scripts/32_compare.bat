@echo off
chcp 65001 >nul
cd /d "%~dp0.."
py lab2\compare_impl.py
echo.
pause
