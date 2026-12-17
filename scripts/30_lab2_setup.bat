@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo Installing SQLAlchemy...
py -m pip install --disable-pip-version-check -q -r requirements.txt
py -c "import sqlalchemy; print('SQLAlchemy', sqlalchemy.__version__, 'OK')"
pause
