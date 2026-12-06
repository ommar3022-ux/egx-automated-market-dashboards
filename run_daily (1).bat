@echo off
REM ============================================================
REM EGX Automated Market Dashboards - Daily runner
REM Runs the incremental update, then the cleaning step, and
REM appends all output to run_log.txt.
REM Scheduled daily with Windows Task Scheduler.
REM
REM Note: PY below assumes Python is available on PATH.
REM If not, replace it with your full python.exe path, e.g.
REM C:\Users\YOUR_NAME\AppData\Local\Programs\Python\Python3xx\python.exe
REM ============================================================
cd /d "%~dp0"
set PYTHONUTF8=1
set PY=python

echo ===== %date% %time% ===== >> run_log.txt
"%PY%" update_egx.py >> run_log.txt 2>&1
"%PY%" clean_data.py >> run_log.txt 2>&1
echo ===== finished %time% ===== >> run_log.txt
