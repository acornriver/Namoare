@echo off
cd /d "%~dp0" || exit /b 1
powershell.exe -NoProfile -File "%~dp0tools\firmware.ps1"
if errorlevel 1 (echo BUILD FAILED) else (echo BUILD OK)
pause
