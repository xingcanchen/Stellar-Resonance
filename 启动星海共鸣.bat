@echo off
setlocal
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PY=.venv\Scripts\python.exe"
if exist "runtime\python.exe" set "PY=runtime\python.exe"
if exist "runtime\ffmpeg.exe" set "PATH=%CD%\runtime;%PATH%"
"%PY%" main.py %1
if errorlevel 1 pause

