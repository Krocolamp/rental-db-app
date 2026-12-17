@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo ================================================================
echo   SETUP: rental-db-app
echo ================================================================
echo.
echo [1/4] Checking Python...
py --version
if errorlevel 1 goto nopython
echo.
echo [2/4] Installing dependencies...
py -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto pipfail
py -c "import psycopg; print('psycopg', psycopg.__version__, 'OK')"
echo.
echo [3/4] Database connection settings...
if exist ".env" goto haveenv
goto askpw

:askpw
echo Enter password for PostgreSQL user "postgres" (input is hidden):
for /f "usebackq delims=" %%p in (`powershell -NoProfile -Command "$s=Read-Host -AsSecureString; [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))"`) do set "PGPW=%%p"
>  .env echo PGHOST=localhost
>> .env echo PGPORT=5432
>> .env echo PGDATABASE=rental_db
>> .env echo PGUSER=postgres
>> .env echo PGPASSWORD=%PGPW%
set PGPW=
echo .env created.
goto checkconn

:haveenv
echo .env already exists - skipped.
goto checkconn

:checkconn
echo.
echo [4/4] Testing connection...
py -c "from model import db; print(db.server_version().split(',')[0])"
echo.
echo ================================================================
echo   Done. Scripts in this folder can now be run.
echo ================================================================
pause
exit /b 0

:nopython
echo.
echo ERROR: py launcher not found.
echo Open a NEW terminal window or reboot the computer.
pause
exit /b 1

:pipfail
echo.
echo ERROR: package installation failed.
pause
exit /b 1
