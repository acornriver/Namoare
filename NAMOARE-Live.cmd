@echo off
cd /d "%~dp0" || exit /b 1
node media\osc.cjs
if errorlevel 1 pause
