@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
py -3 -V >nul 2>&1
if errorlevel 1 goto usepython
py -3 -B fieldnotes.py windows
goto done
:usepython
python -V >nul 2>&1
if errorlevel 1 goto missing
python -B fieldnotes.py windows
goto done
:missing
echo Install Python 3.10 or newer from https://www.python.org/downloads/windows/ and try again.
:done
pause
