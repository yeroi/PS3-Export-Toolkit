@echo off
cd /d "%~dp0"
if "%~1"=="" (start "" pyw -3 gui.py & exit /b)
if /i "%~1"=="--cli" (py -3 cli.py & exit /b)
py -3 cli.py %*
