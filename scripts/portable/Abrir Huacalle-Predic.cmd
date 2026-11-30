@echo off
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
"%~dp0python\python.exe" "%~dp0scripts\portable_demo.py"
pause
