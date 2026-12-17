@echo off
chcp 65001 >nul
cd /d "%~dp0.."
if not exist logs mkdir logs
(
  echo === python ===
  py --version 2>&1
  echo === pip ===
  py -m pip --version 2>&1
  echo === psycopg ===
  py -c "import psycopg; print(psycopg.__version__)" 2>&1
  echo === env file ===
  if exist .env (echo .env present) else (echo .env MISSING)
  echo === connection ===
  py -c "from model import db; print(db.server_version())" 2>&1
  echo === equipment columns ===
  py -c "from model import db; print([r['column_name'] for r in db.fetch_all(\"SELECT column_name FROM information_schema.columns WHERE table_name='equipment' ORDER BY ordinal_position\")])" 2>&1
  echo === row counts ===
  py -c "from model import entities; print(entities.table_stats())" 2>&1
) > logs\diag.txt 2>&1
type logs\diag.txt
pause
