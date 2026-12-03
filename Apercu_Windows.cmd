@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 portail.py apercu
goto done
:usepython
python portail.py apercu
:done
if errorlevel 1 pause
