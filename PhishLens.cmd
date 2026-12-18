@echo off
setlocal
cd /d "%~dp0"
title PhishLens
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
set "MPLCONFIGDIR=%CD%\data\demo\mpl"
set "PYTHONUTF8=1"
echo PhishLens - Starting the local demo...
echo Leave this window open during the presentation. Press Ctrl+C to stop.
"%PY%" src\demo_server.py --open
if errorlevel 1 (
  echo Check the setup instructions in DEMO.md.
  pause
)
