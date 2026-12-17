@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if not exist logs mkdir logs
(
echo ##### SCENARIO: sample_rental #####
py main.py < scenarios\sample_rental.txt
echo.
echo ##### SCENARIO: crud #####
py main.py < scenarios\crud.txt
echo.
echo ##### SCENARIO: errors #####
py main.py < scenarios\errors.txt
echo.
echo ##### SCENARIO: search_1 #####
py main.py < scenarios\search_1.txt
echo.
echo ##### SCENARIO: search_2 #####
py main.py < scenarios\search_2.txt
echo.
echo ##### SCENARIO: search_3 #####
py main.py < scenarios\search_3.txt
echo.
echo ##### SCENARIO: search_4 #####
py main.py < scenarios\search_4.txt
echo.
echo ##### SCENARIO: search_5 #####
py main.py < scenarios\search_5.txt
) > logs\demo.log 2>&1
echo Done. Full transcript: logs\demo.log
pause
